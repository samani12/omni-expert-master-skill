import argparse
from .router import route_task

def main():
    parser = argparse.ArgumentParser(description="OMNI EXPERT transparent demo router")
    parser.add_argument("task", help="Task description")
    args = parser.parse_args()
    route = route_task(args.task)
    print(f"Lead specialist: {route.lead}")
    print("Supporting specialists: " + (", ".join(route.support) if route.support else "none"))
    print("Note: this is a deterministic demo router, not an autonomous AI agent.")

if __name__ == "__main__":
    main()