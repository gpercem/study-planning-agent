from agent.states import AgentState  # Import named states so workflow transitions remain explicit after refactoring. 

from domain.models import StudyPlan  # Import StudyPlan so the orchestrator can return a valid empty result when needed. 

from ports.calendar_port import CalendarUnavailableError  # Import the provider-independent calendar failure defined by the port. 

class StudyPlanningOrchestrator:  # Define the application component that coordinates observation, tool use, planning, memory, and result delivery. 

    def __init__(self, planner, calendar, memory, repository=None):  # Receive dependencies from the composition root instead of constructing concrete classes internally.

        self.planner = planner  # Store the planning component behind a small cohesive responsibility. 

        self.calendar = calendar  # Store an object that satisfies the CalendarPort contract. 

        self.memory = memory  # Store an object that satisfies the MemoryStore contract. 

        self.repository = repository  # Store the optional persistence port used by the Week 6 application.

        self.request_id = None  # Keep the planning request identifier for its state and tool-call records.

        self.state = AgentState.IDLE  # Start the agent workflow in the Idle state. 

    def move_to(self, new_state):  # Define one helper so all state changes are handled consistently. 

        self.state = new_state  # Replace the current state with the supplied next state. 

        print(f"STATE -> {self.state.value}")  # Print the state transition so the run remains easy to compare with the Week 4 state diagram. 

        self.memory.append(f"State: {self.state.value}", request_id=self.request_id)  # Persist the transition through the MemoryStore abstraction.

        if self.repository is not None and self.request_id is not None:  # Persist task state when a repository was supplied.

            self.repository.update_request_state(self.request_id, self.state.value)  # Store the latest workflow state.

    def generate_plan(self, student, assignments):  # Define the main application use case coordinated by the orchestrator. 

        print(f"REQUEST -> Generate weekly plan for {student.name}")  # Show the incoming user goal that starts the workflow. 

        if self.repository is not None:  # Persist inputs before creating records that reference them.

            self.repository.save_student(student)  # Store the student referenced by this request and its plan.

            self.repository.save_assignments(student.student_id, assignments)  # Store assignments referenced by plan items.

            self.request_id = self.repository.create_request(student.student_id)  # Track each workflow with its own request.

            print(f"REQUEST -> {self.request_id} created for {student.name}")  # Display the persistent request identifier.

        self.move_to(AgentState.OBSERVING)  # Enter Observing before validating the supplied assignment list. 

        if not assignments:  # Decide whether the workflow has enough assignment input to continue safely. 

            self.move_to(AgentState.WAITING_FOR_INPUT)  # Enter WaitingForInput when the required domain data is missing. 

            print("RESULT -> Please enter at least one assignment.")  # Explain the missing-input result instead of inventing data. 

            return StudyPlan(student=student)  # Return an empty but valid StudyPlan object. 

        self.move_to(AgentState.CALLING_TOOL)  # Enter the tool-call state before asking the calendar abstraction for availability. 

        try:  # Protect the application workflow because an external adapter may fail. 

            availability = self.calendar.get_availability()  # Call the calendar through its port without knowing the adapter implementation. 

            if self.repository is not None and self.request_id is not None:  # Keep the external action trace outside the domain model.

                self.repository.log_tool_call(self.request_id, "calendar.get_availability", "success", f"Received {len(availability)} availability slots.")  # Persist the successful calendar call.

            self.memory.append("Tool result: calendar availability received", request_id=self.request_id)  # Store a provider-independent event through the memory abstraction.

        except CalendarUnavailableError as error:  # Handle the provider-independent error exposed by CalendarPort. 

            if self.repository is not None and self.request_id is not None:  # Persist failed external calls for later inspection.

                self.repository.log_tool_call(self.request_id, "calendar.get_availability", "failed", str(error))  # Record the calendar failure.

            self.move_to(AgentState.FAILED)  # Enter Failed when calendar availability cannot be obtained. 

            print(f"RESULT -> Could not generate plan: {error}")  # Return a clear user-facing explanation of the failure. 

            return StudyPlan(student=student)  # Return an empty plan while keeping the application stable. 

        self.move_to(AgentState.PLANNING)  # Enter Planning after all information required by the Planner is available. 

        plan = self.planner.create_plan(student=student, assignments=assignments, availability=availability)  # Delegate planning rules instead of embedding them in orchestration code. 

        if self.repository is not None:  # Persist the generated plan through the repository abstraction.

            plan_id = self.repository.save_plan(plan)  # Store its header and plan items as related rows.

            print(f"DATABASE -> study plan {plan_id} saved")  # Confirm that the generated plan was persisted.

        self.memory.append("Generated study plan", request_id=self.request_id)  # Persist successful plan generation through the MemoryStore port.

        self.move_to(AgentState.COMPLETED)  # Enter Completed after the planner has returned the final plan. 

        print("RESULT -> Study plan generated")  # Tell the presentation layer that the goal completed successfully. 

        return plan  # Return the generated StudyPlan to the caller.
