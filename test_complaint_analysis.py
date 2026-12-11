
from agents.supervisor_agent import supervisor_agent
from agents.complaint_analysis_agent import complaint_analysis_agent

print("=" * 60, flush=True)
print("AURA - COMPLAINT ANALYSIS AGENT TEST", flush=True)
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
    print("Supervisor result:", supervisor_result, flush=True)

    print("\n[2] Running Complaint Analysis Agent...", flush=True)

    analysis_result = complaint_analysis_agent(
        complaint=complaint,
        supervisor_result=supervisor_result
    )

    print("\nCUSTOMER COMPLAINT:")
    print(complaint)

    print("\nCOMPLAINT ANALYSIS RESULT:")

    for key, value in analysis_result.items():
        print(f"\n{key}: {value}")

    print("\nCOMPLAINT ANALYSIS AGENT TEST SUCCESSFUL!")

except Exception as error:
    print("\nCOMPLAINT ANALYSIS AGENT TEST FAILED!")
    print(type(error).__name__, error)
