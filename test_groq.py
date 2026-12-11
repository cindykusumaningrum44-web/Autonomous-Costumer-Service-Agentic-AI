
from tools.groq_client import generate_response

print("=" * 50)
print("AURA - GROQ API TEST")
print("=" * 50)

try:
    result = generate_response(
        "Explain what a customer complaint is "
        "in two sentences."
    )

    print("\nAPI RESPONSE:")
    print(result)

    print("\nGROQ API CONNECTION SUCCESSFUL!")

except Exception as error:
    print("\nGROQ API CONNECTION FAILED!")
    print(error)
