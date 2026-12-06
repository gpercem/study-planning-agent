from agent.states import AgentState  # Reuse the established request-state vocabulary.
from domain.models import StudyPlan  # Return an empty StudyPlan when reflection rejects a plan.


class AgentCoordinator:  # Control planning first, followed by conditional reflection.
    def __init__(self, planning_agent, reflection_agent, memory):  # Inject role and memory dependencies.
        self.planning_agent = planning_agent  # Specialist responsible for generating a plan.
        self.reflection_agent = reflection_agent  # Specialist responsible for reviewing that plan.
        self.memory = memory  # Persist coordination outcomes through the existing memory port.
        self.last_reflection = None  # Store the latest ReflectionResult for callers or tests to inspect.

    def run(self, student, assignments):  # Execute one deterministic multi-agent workflow.
        self.last_reflection = None  # Clear any previous review result before starting a new run.
        print("COORDINATOR -> planning phase started")  # Mark the planning phase in the trace.
        plan = self.planning_agent.execute(student, assignments)  # Ask for a candidate result.
        state = self.planning_agent.orchestrator.state  # Read the actual terminal workflow state.
        request_id = getattr(self.planning_agent.orchestrator, "last_request_id", None)  # Link events to the request.
        if state != AgentState.COMPLETED:  # Never approve missing-input or failed requests.
            print(f"COORDINATOR -> reflection skipped because planning state is {state.value}")  # Explain.
            self.memory.append(f"Coordination stopped before reflection: {state.value}", request_id=request_id)  # Save evidence.
            return plan  # Preserve the original controlled result.
        print("COORDINATOR -> reflection phase started")  # Mark the second specialist phase.
        reflection = self.reflection_agent.review(assignments, plan)  # Inspect the candidate plan.
        self.last_reflection = reflection  # Keep the review decision for inspection.
        for check in reflection.checks:  # Surface every successful check.
            print(f"REFLECTION CHECK -> {check}")  # Print check evidence.
        for issue in reflection.issues:  # Surface each discovered issue.
            print(f"REFLECTION ISSUE -> {issue}")  # Print rejection evidence.
        if reflection.accepted:  # Accept a candidate with no issues.
            print("REFLECTION -> ACCEPTED")  # Make the decision visible.
            self.memory.append("Reflection accepted the generated study plan", request_id=request_id)  # Persist acceptance.
            print("COORDINATOR -> completed")  # Mark the end of coordination.
            return plan  # Return the accepted StudyPlan.
        print("REFLECTION -> REJECTED")  # Make rejection visible to the caller.
        self.memory.append(  # Save all rejection reasons for later inspection.
            "Reflection rejected the generated study plan: " + "; ".join(reflection.issues),
            request_id=request_id,
        )  # Complete the persistent rejection event.
        if request_id is not None:  # Update the persisted request status to Rejected.
            self.planning_agent.orchestrator.move_to(AgentState.REJECTED, request_id)
        else:
            self.planning_agent.orchestrator.state = AgentState.REJECTED
        print("RESULT -> Study plan rejected due to scheduling conflict or policy violation.")  # Inform the user safely.
        print("COORDINATOR -> completed")  # Mark the end of coordination.
        return StudyPlan(student=student)  # Never return a rejected plan as a valid result.
