
from agents.supervisor_agent import supervisor_agent
from agents.complaint_analysis_agent import complaint_analysis_agent
from agents.policy_resolution_agent import policy_resolution_agent


print("=" * 60, flush=True)
print("AURA - POLICY & RESOLUTION AGENT TEST", flush=True)
print("=" * 60, flush=True)


complaint = """
I received my order yesterday, but the product arrived
with a broken screen. I would like a replacement.
"""


try:
    print("\n[1] Running Supervisor Agent...", flush=True)

    supervisor_result = supervisor_agent(
        complaint=complaint,
        has_image=False
    )

    print("Supervisor completed.", flush=True)


    print("\n[2] Running Complaint Analysis Agent...", flush=True)

    analysis_result = complaint_analysis_agent(
        complaint=complaint,
        supervisor_result=supervisor_result
    )

    print("Complaint Analysis completed.", flush=True)


    print("\n[3] Running Policy & Resolution Agent...", flush=True)

    resolution_result = policy_resolution_agent(
        complaint=complaint,
        complaint_analysis_result=analysis_result
    )

    print("\nPOLICY & RESOLUTION RESULT:")

    for key, value in resolution_result.items():
        print(f"\n{key}: {value}")

    print("\nPOLICY & RESOLUTION AGENT TEST SUCCESSFUL!")


except Exception as error:
    print("\nPOLICY & RESOLUTION AGENT TEST FAILED!")
    print(type(error).__name__, error)
