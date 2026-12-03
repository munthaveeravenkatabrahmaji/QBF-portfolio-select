import sys
from app.models import ExecutionStep, ExecutionStepStatus
from app.schemas import ExecutionStepOut

step = ExecutionStep(
    id=1,
    solver_run_id=1,
    step_name="QBF_PARSED",
    status=ExecutionStepStatus.COMPLETED,
    meta_data={"key": "value"}
)

print("Step attributes:")
print("step.meta_data:", step.meta_data)
print("step.metadata:", type(step.metadata))

try:
    validated = ExecutionStepOut.model_validate(step)
    print("Direct validation success:", validated)
except Exception as e:
    print("Direct validation failed as expected:", e)
