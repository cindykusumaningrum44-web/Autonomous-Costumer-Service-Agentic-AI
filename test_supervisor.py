
from agents.supervisor_agent import supervisor_agent


print("=" * 55)
print("AURA - SUPERVISOR AGENT TEST")
print("=" * 55)

complaint = """
I received my order yesterday, but the product arrived
with a broken screen. I would like a replacement.
"""

try:
    result = supervisor_agent(
        complaint=complaint,
        has_image=False
    )

    print("\nCUSTOMER COMPLAINT:")
    print(complaint)

    print("\nSUPERVISOR ANALYSIS:")
    for key, value in result.items():
        print(f"{key}: {value}")

    print("\nSUPERVISOR AGENT TEST SUCCESSFUL!")

except Exception as error:
    print("\nSUPERVISOR AGENT TEST FAILED!")
    print(error)

