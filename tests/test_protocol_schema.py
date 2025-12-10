# tests/test_protocol_schema.py
import json
import yaml
from jsonschema import validate

with open("curation/schema/protocol_schema.json") as f:
    schema = json.load(f)

def test_yaml_files():
    import os
    base = "curation/protocols"
    for file in os.listdir(base):
        if file.endswith(".yaml"):
            with open(f"{base}/{file}") as yf:
                data = yaml.safe_load(yf)
            validate(instance=data, schema=schema)
