# Contributing

Use a supported Ruby distribution. Edit lib/ or templates/ and run ruby --disable-gems scripts/build.rb to regenerate the executable. Keep two-space indentation, LF endings, short methods and explicit failures. Run the README checks in a clean distribution tree. Use synthetic fixtures only.

Describe the change, related issue, platform and checks. Identify any new data flows, permissions, billable calls and rollback steps. Separate mocked results from live evidence. Use short imperative commit subjects. Never include credentials, host paths or raw logs.

## Python primary implementation

Use Python 3.14 from the dedicated project environment. Run these commands from the distribution root.

```
./.venv/bin/python3 -m ai_dev_sandbox --help
./.venv/bin/python3 -m unittest discover -s tests -v
```

Keep tests offline and use temporary synthetic directories. Maintain TRACEABILITY.md alongside PROJECT_STATUS.md. Native build instructions are in docs/builds.md. The Ruby commands above apply to the reference prototype and manual. Run the release scanner only in a clean distribution checkout without a virtual environment or bytecode.
