
from agents.visual_inspection_agent import visual_inspection_agent

print("=" * 60, flush=True)
print("AURA - VISUAL INSPECTION AGENT TEST", flush=True)
print("=" * 60, flush=True)

image_path = input(
    "\nMasukkan lokasi file gambar: "
).strip().strip('"')

complaint = """
I received my order yesterday, but the product arrived
with a broken screen. I would like a replacement.
"""

try:
    print("\nAnalyzing customer image...", flush=True)

    result = visual_inspection_agent(
        image_path=image_path,
        complaint=complaint
    )

    print("\nVISUAL INSPECTION RESULT:")

    for key, value in result.items():
        print(f"\n{key}: {value}")

    print("\nVISUAL INSPECTION AGENT TEST SUCCESSFUL!")

except Exception as error:
    print("\nVISUAL INSPECTION AGENT TEST FAILED!")
    print(type(error).__name__, error)
