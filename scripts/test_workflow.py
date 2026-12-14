
import json
import traceback

from orchestration.graph import run_aura


print("=" * 60, flush=True)
print("AURA - MULTI-AGENT WORKFLOW TEST", flush=True)
print("=" * 60, flush=True)


complaint = input(
    "\nMasukkan keluhan pelanggan: "
).strip()


image_path = input(
    "\nMasukkan lokasi gambar (Enter jika tidak ada): "
).strip().strip('"')


if not image_path:
    image_path = None


try:

    print("\nStarting AURA workflow...", flush=True)

    result = run_aura(
        complaint=complaint,
        image_path=image_path
    )

    print("\n" + "=" * 60)
    print("FINAL AURA RESULT")
    print("=" * 60)

    print(
        json.dumps(
            result["final_response"],
            indent=4,
            ensure_ascii=False
        )
    )

    print(
        "\nWorkflow status:",
        result["workflow_status"]
    )

    print("\nAURA WORKFLOW TEST SUCCESSFUL!")


except Exception as error:

    print("\nAURA WORKFLOW TEST FAILED!")

    print(type(error).__name__, error)

    traceback.print_exc()
