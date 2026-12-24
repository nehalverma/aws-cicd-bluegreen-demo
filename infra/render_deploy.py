"""Render CodeDeployToECS input artifacts from checked-in templates and CodeBuild vars."""
import json
import os
from pathlib import Path

root = Path(__file__).resolve().parents[1]
image_uri = os.environ["IMAGE_URI"]
version = os.environ["RELEASE_VERSION"]
role = os.environ["EXECUTION_ROLE_ARN"]
log_group = os.environ["APP_LOG_GROUP_NAME"]
region = os.environ["AWS_DEFAULT_REGION"]

text = (root / "infra/taskdef.template.json").read_text()
for before, after in {
    "__EXECUTION_ROLE_ARN__": role,
    "__LOG_GROUP_NAME__": log_group,
    "__AWS_REGION__": region,
    "__RELEASE_VERSION__": version,
}.items():
    text = text.replace(before, after)

settings = json.loads((root / "demo-settings.json").read_text())
assert isinstance(settings.get("fail_health"), bool), "fail_health must be a boolean"
task = json.loads(text)
task["containerDefinitions"][0]["environment"][1]["value"] = "1" if settings["fail_health"] else "0"
assert task["containerDefinitions"][0]["image"] == "<IMAGE1_NAME>"
assert task["containerDefinitions"][0]["name"] == "storefront"
(root / "taskdef.json").write_text(json.dumps(task, indent=2) + "\n")
(root / "appspec.yaml").write_text((root / "infra/appspec.template.yaml").read_text())
(root / "imageDetail.json").write_text(json.dumps({"ImageURI": image_uri}, indent=2) + "\n")
print("Rendered taskdef.json, appspec.yaml and imageDetail.json for", version)
