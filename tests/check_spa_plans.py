"""Check real CloudFront plans from credential-free Terraform mock runs."""

import json
import subprocess
import sys


result = subprocess.run(
    ["terraform", "test", "-filter=tests/spa_fallback.tftest.hcl", "-json", "-verbose"],
    text=True,
    capture_output=True,
)
events = []
for line in result.stdout.splitlines():
    try:
        events.append(json.loads(line))
    except ValueError:
        pass
if result.returncode:
    for event in events:
        if event.get("type") == "diagnostic":
            print(event.get("diagnostic", {}), file=sys.stderr)
    print(result.stderr, file=sys.stderr)
    raise SystemExit(result.returncode)

plans = [event for event in events if event.get("type") == "test_plan"]
assert len(plans) == 2, "Expected both default and SPA resource plans"
for event in plans:
    plan = event["test_plan"]
    changes = plan["resource_changes"]
    distribution = next(
        change for change in changes
        if change["address"] == "module.cdn.aws_cloudfront_distribution.this[0]"
    )["change"]["after"]
    name = event.get("@testrun")
    errors = distribution.get("custom_error_response") or []
    if name == "default_errors":
        assert errors == [], "Omitting the setting must preserve default error handling"
    else:
        assert name == "spa_errors", name
        assert {rule["error_code"] for rule in errors} == {403, 404}, errors
        assert all(
            rule["response_code"] == 200
            and rule["response_page_path"] == "/index.html"
            and rule["error_caching_min_ttl"] == 0
            for rule in errors
        ), errors
    behavior = distribution["default_cache_behavior"][0]
    assert not behavior.get("function_association"), "No blanket request rewrite is needed"
    print(f"{name}: CloudFront plan and private-bucket contract passed")
