"""Contract checks for the first model extension release."""

from pathlib import Path

import pytest
import yaml
from jsonschema import Draft202012Validator
from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parents[2]
RELEASE = ROOT / "releases/0.1.0/runtimeconditions.extension.yaml"
SCHEMAS = REPO / "tooling/extension-bindings/model"
EXTENSION_ID = (
    "https://runtimeconditions.io/extensions/rc/model/0.1.0/"
    "runtimeconditions.extension.yaml"
)
TEXT_TYPES = [
    "openai_chat_completions",
    "openai_responses",
    "openai_realtime",
    "anthropic_messages",
    "gemini_generate_content",
    "gemini_interactions",
    "ollama_chat",
    "bedrock_converse",
    "bedrock_invoke",
]
EMBEDDING_TYPES = [
    "openai_embeddings",
    "gemini_embed_content",
    "ollama_embed",
    "bedrock_invoke_embeddings",
]
ALL_TYPES = TEXT_TYPES + EMBEDDING_TYPES
BEDROCK_TYPES = ["bedrock_converse", "bedrock_invoke", "bedrock_invoke_embeddings"]
INVOKE_TYPES = ["bedrock_invoke", "bedrock_invoke_embeddings"]
OPERATIONS = {
    "bedrock_converse": [
        "Converse", "ConverseStream", "CountTokens", "ApplyGuardrail", "InvokeGuardrailChecks",
    ],
    "bedrock_invoke": [
        "InvokeModel", "InvokeModelWithResponseStream", "InvokeModelWithBidirectionalStream",
        "StartAsyncInvoke", "GetAsyncInvoke", "ListAsyncInvokes", "CountTokens", "ApplyGuardrail",
        "InvokeGuardrailChecks",
    ],
    "bedrock_invoke_embeddings": ["InvokeModel"],
    "anthropic_messages": [
        "InvokeModel", "InvokeModelWithResponseStream", "CountTokens", "ApplyGuardrail",
        "InvokeGuardrailChecks",
    ],
    "openai_chat_completions": [
        "InvokeModel", "InvokeModelWithResponseStream", "CountTokens", "ApplyGuardrail",
        "InvokeGuardrailChecks",
    ],
}
EXAMPLES = [
    "support-assistant-profile.yaml",
    "invoice-reader-profile.yaml",
    "model-switch-profile.yaml",
]


def read_yaml(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def fields_of(interface_type):
    fields = {"model", "region", "capabilities"}
    if interface_type not in BEDROCK_TYPES:
        fields.add("provider")
    fields.add("minContextTokens" if interface_type in TEXT_TYPES else "dimensions")
    if interface_type in INVOKE_TYPES:
        fields.add("bodyFormat")
    if interface_type in OPERATIONS:
        fields.add("operations")
    return fields


@pytest.fixture(scope="module")
def release():
    return read_yaml(RELEASE)


class TypeValidator:
    """Checks a Condition the way a profile validator does for one interface type.

    It applies every schema of the type, the allowed operation names, and the rule that a field
    declared for some interface types may only be used on those types.
    """

    def __init__(self, interface_type, spec):
        self.interface_type = interface_type
        self.validators = [
            Draft202012Validator(entry["schema"])
            for entry in spec["schemas"]
            if entry["appliesToInterfaceType"] == interface_type
        ]
        self.declared = {
            entry["name"] for entry in spec["interfaceFields"] if entry["targetType"] == interface_type
        }
        self.declared_anywhere = {entry["name"] for entry in spec["interfaceFields"]}
        self.operations = {
            value
            for entry in spec["fieldValues"]
            if entry["targetType"] == interface_type and entry["field"] == "interface.operations[].name"
            for value in entry["values"]
        }

    def errors(self, document):
        found = [error.message for validator in self.validators for error in validator.iter_errors(document)]
        interface = document.get("interface") if isinstance(document, dict) else None
        if isinstance(interface, dict):
            for field in interface:
                if field in self.declared_anywhere and field not in self.declared:
                    found.append(f"{field} is not a field of {self.interface_type}")
            for entry in interface.get("operations") or []:
                if isinstance(entry, dict) and entry.get("name") not in self.operations:
                    found.append(f"{entry.get('name')} is not an operation of {self.interface_type}")
        return found

    def validate(self, document):
        assert self.errors(document) == []

    def is_valid(self, document):
        return not self.errors(document)


@pytest.fixture(scope="module")
def validators(release):
    return {name: TypeValidator(name, release["spec"]) for name in ALL_TYPES}


def condition(interface_type, configuration=None, **fields):
    if interface_type in BEDROCK_TYPES and "operations" not in fields:
        fields["operations"] = [{"name": OPERATIONS[interface_type][0]}]
    result = {"kind": "rc.model", "interface": {"type": interface_type, **fields}}
    if configuration is not None:
        result["configuration"] = configuration
    return result


def env(*pairs):
    return [{"property": prop, "name": name} for prop, name in pairs]


def test_release_identity_and_package_registration(release):
    assert release["metadata"]["id"] == EXTENSION_ID
    assert release["metadata"]["version"] == "0.1.0"
    assert [kind["name"] for kind in release["spec"]["kinds"]] == ["rc.model"]
    catalog = read_yaml(REPO / "tooling/extension-bindings/packages.yaml")
    for document, schema_name in [
        (release, "runtimeconditions.extension-semantic.schema.yaml"),
        (catalog, "runtimeconditions.package-catalog.schema.yaml"),
    ]:
        Draft202012Validator(read_yaml(SCHEMAS / schema_name)).validate(document)
    package = catalog["packages"]["model"]
    assert package["rootExtension"] == EXTENSION_ID
    assert set(package["languages"]) == {"go", "python", "typescript", "java", "rust"}


def test_every_interface_type_has_an_interface_and_a_configuration_schema(release):
    spec = release["spec"]
    assert [entry["name"] for entry in spec["interfaceTypes"]] == ALL_TYPES
    ids = {}
    for entry in spec["schemas"]:
        assert entry["appliesToKind"] == "rc.model"
        assert entry["description"]
        Draft202012Validator.check_schema(entry["schema"])
        ids.setdefault(entry["appliesToInterfaceType"], []).append(entry["id"])
    assert set(ids) == set(ALL_TYPES)
    for interface_type, found in ids.items():
        base = "rc-model-" + interface_type.replace("_", "-")
        assert sorted(found) == [base, base + "-configuration"]
    [field] = spec["conditionFields"]
    assert field["name"] == "configuration"
    assert field["appliesToKinds"] == ["rc.model"]
    assert field["appliesToInterfaceTypes"] == ALL_TYPES


def test_interface_fields_match_the_schemas(release):
    spec = release["spec"]
    for interface_type in ALL_TYPES:
        declared = {
            entry["name"] for entry in spec["interfaceFields"] if entry["targetType"] == interface_type
        }
        assert declared == fields_of(interface_type)
        [schema] = [
            entry["schema"]
            for entry in spec["schemas"]
            if entry["id"] == "rc-model-" + interface_type.replace("_", "-")
        ]
        properties = schema["properties"]["interface"]["properties"]
        assert set(properties) == declared | {"type"}
    assert all(entry["description"] for entry in spec["interfaceFields"])


def test_only_operations_have_a_closed_list(release):
    domains = {}
    for entry in release["spec"]["fieldValues"]:
        assert entry["field"] == "interface.operations[].name"
        assert set(entry["valueDescriptions"]) == set(entry["values"])
        domains[entry["targetType"]] = entry["values"]
    assert domains == OPERATIONS


@pytest.mark.parametrize("interface_type", ALL_TYPES)
def test_type_alone_is_enough(validators, interface_type):
    validators[interface_type].validate(condition(interface_type))
    validators[interface_type].validate({**condition(interface_type), "name": "model", "optional": True})


@pytest.mark.parametrize("interface_type", BEDROCK_TYPES)
def test_bedrock_types_need_their_operations(validators, interface_type):
    check = validators[interface_type]
    bare = {"kind": "rc.model", "interface": {"type": interface_type}}
    assert not check.is_valid(bare)
    check.validate(condition(interface_type, operations=[{"name": name} for name in OPERATIONS[interface_type]]))
    for operations in ([], [{"name": "DeleteBucket"}], [{"name": "InvokeModel", "role": "x"}],
                       ["InvokeModel"], [{"name": OPERATIONS[interface_type][0]}] * 2):
        assert not check.is_valid(condition(interface_type, operations=operations))


def test_converse_is_not_an_invoke_operation(validators):
    assert not validators["bedrock_invoke"].is_valid(condition("bedrock_invoke", operations=[{"name": "Converse"}]))
    assert not validators["bedrock_converse"].is_valid(
        condition("bedrock_converse", operations=[{"name": "InvokeModel"}])
    )


@pytest.mark.parametrize("interface_type", ["anthropic_messages", "openai_chat_completions"])
def test_operations_for_api_shapes_sent_through_invoke_model(validators, interface_type):
    check = validators[interface_type]
    check.validate(
        condition(interface_type, provider="amazon_bedrock_runtime", operations=[{"name": "InvokeModel"}])
    )
    assert not check.is_valid(condition(interface_type, operations=[{"name": "Converse"}]))


@pytest.mark.parametrize("interface_type", sorted(set(ALL_TYPES) - set(OPERATIONS)))
def test_operations_only_where_declared(validators, interface_type):
    assert not validators[interface_type].is_valid(condition(interface_type, operations=[{"name": "InvokeModel"}]))


@pytest.mark.parametrize("interface_type", ALL_TYPES)
def test_model_region_and_capabilities_are_accepted(validators, interface_type):
    validators[interface_type].validate(
        condition(
            interface_type,
            model="us.anthropic.claude-haiku-4-5-20251001-v1:0",
            region="us-east-1",
            capabilities=["streaming", "tool_use", "something_new"],
        )
    )


@pytest.mark.parametrize("interface_type", ALL_TYPES)
@pytest.mark.parametrize(
    "fields",
    [
        {"model": ""},
        {"model": ["a", "b"]},
        {"region": "US-EAST-1"},
        {"region": "us east 1"},
        {"capabilities": []},
        {"capabilities": ["vision", "vision"]},
        {"capabilities": ["Vision"]},
        {"capabilities": ["tool-use"]},
        {"capabilities": "vision"},
    ],
)
def test_rejects_bad_values(validators, interface_type, fields):
    assert not validators[interface_type].is_valid(condition(interface_type, **fields))


@pytest.mark.parametrize("interface_type", sorted(set(ALL_TYPES) - set(BEDROCK_TYPES)))
def test_provider_is_open(validators, interface_type):
    check = validators[interface_type]
    for provider in ("openai", "amazon_bedrock_runtime", "some_new_service"):
        check.validate(condition(interface_type, provider=provider))
    for provider in ("", "Azure", "azure-openai", 3):
        assert not check.is_valid(condition(interface_type, provider=provider))


@pytest.mark.parametrize("interface_type", BEDROCK_TYPES)
def test_bedrock_types_have_no_provider(validators, interface_type):
    assert not validators[interface_type].is_valid(condition(interface_type, provider="amazon_bedrock_runtime"))


@pytest.mark.parametrize("interface_type", TEXT_TYPES)
def test_context_size_only_on_text_types(validators, interface_type):
    check = validators[interface_type]
    check.validate(condition(interface_type, minContextTokens=128000))
    for tokens in (0, -1, 1.5, "128000", None):
        assert not check.is_valid(condition(interface_type, minContextTokens=tokens))
    assert not check.is_valid(condition(interface_type, dimensions=1536))


@pytest.mark.parametrize("interface_type", EMBEDDING_TYPES)
def test_dimensions_only_on_embedding_types(validators, interface_type):
    check = validators[interface_type]
    check.validate(condition(interface_type, dimensions=1536, capabilities=["vision"]))
    for dimensions in (0, -1, 1.5, "1536"):
        assert not check.is_valid(condition(interface_type, dimensions=dimensions))
    assert not check.is_valid(condition(interface_type, minContextTokens=8192))


@pytest.mark.parametrize("interface_type", INVOKE_TYPES)
def test_body_format(validators, interface_type):
    check = validators[interface_type]
    for body in ("titan_text", "cohere_embed", "a_new_format"):
        check.validate(condition(interface_type, bodyFormat=body))
    for body in ("anthropic_messages", "openai_chat_completions", "openai_responses", "Titan", ""):
        assert not check.is_valid(condition(interface_type, bodyFormat=body))


@pytest.mark.parametrize("interface_type", sorted(set(ALL_TYPES) - set(INVOKE_TYPES)))
def test_body_format_only_on_invoke_types(validators, interface_type):
    assert not validators[interface_type].is_valid(condition(interface_type, bodyFormat="titan_text"))


@pytest.mark.parametrize("interface_type", ALL_TYPES)
def test_schema_checks_its_own_type(validators, interface_type):
    other = "openai_embeddings" if interface_type != "openai_embeddings" else "openai_responses"
    assert not validators[interface_type].is_valid(condition(other))


def test_fields_from_other_extensions_are_allowed(validators):
    validators["openai_chat_completions"].validate(
        {**condition("openai_chat_completions", replicas=3), "replicas": 3}
    )


@pytest.mark.parametrize("interface_type", ALL_TYPES)
def test_configuration_accepts_any_setting(validators, interface_type):
    entries = [
        {"property": prop, "name": "MODEL_" + prop.upper(), "sensitive": prop == "apiKey", "required": True}
        for prop in ("apiKey", "baseUrl", "region", "selector", "someNewSetting")
    ]
    check = validators[interface_type]
    check.validate(condition(interface_type, {"env": entries}))
    check.validate(condition(interface_type, {"alternatives": [{"env": entries[:1]}, {"env": entries}]}))


@pytest.mark.parametrize("interface_type", ALL_TYPES)
@pytest.mark.parametrize(
    "configuration",
    [
        {},
        {"env": []},
        {"env": [{"property": "apiKey"}]},
        {"env": [{"name": "MODEL_KEY"}]},
        {"env": [{"property": "ApiKey", "name": "MODEL_KEY"}]},
        {"env": [{"property": "api_key", "name": "MODEL_KEY"}]},
        {"env": [{"property": "apiKey", "name": ""}]},
        {"env": [{"property": "apiKey", "name": "1KEY"}]},
        {"env": [{"property": "apiKey", "name": "MODEL KEY"}]},
        {"env": [{"property": "apiKey", "name": "model.key"}]},
        {"env": [{"property": "apiKey", "name": "MODEL_KEY", "value": "secret"}]},
        {"env": [{"property": "apiKey", "name": "MODEL_KEY", "sensitive": "yes"}]},
        {"env": [{"property": "apiKey", "name": "MODEL_KEY", "required": "yes"}]},
        {"env": env(("apiKey", "MODEL_KEY"), ("apiKey", "MODEL_KEY"))},
        {"env": env(("apiKey", "MODEL_KEY")), "alternatives": []},
        {"alternatives": [{"env": env(("apiKey", "MODEL_KEY"))}]},
        {"alternatives": [{"env": env(("apiKey", "A"))}, {"env": []}]},
        {"alternatives": [{"env": env(("apiKey", "A"))}, {"provider": "openai"}]},
        {"apiKey": "MODEL_KEY"},
        ["MODEL_KEY"],
        "MODEL_KEY",
    ],
)
def test_configuration_rejects_bad_shapes(validators, interface_type, configuration):
    assert not validators[interface_type].is_valid(condition(interface_type, configuration))


@pytest.mark.parametrize("interface_type", sorted(set(ALL_TYPES) - set(BEDROCK_TYPES)))
def test_provider_is_said_in_one_place(validators, interface_type):
    check = validators[interface_type]
    choices = {
        "alternatives": [
            {"provider": "openai", "env": env(("apiKey", "OPENAI_API_KEY"))},
            {"provider": "amazon_bedrock_mantle", "env": env(("apiKey", "AWS_BEARER_TOKEN_BEDROCK"))},
        ]
    }
    check.validate(condition(interface_type, choices))
    assert not check.is_valid(condition(interface_type, choices, provider="openai"))
    plain = {"alternatives": [{"env": env(("apiKey", "A"))}, {"env": env(("apiKey", "B"))}]}
    check.validate(condition(interface_type, plain, provider="openai"))
    for bad in ("", "Open AI"):
        alternatives = {"alternatives": [{"provider": bad, "env": env(("apiKey", "A"))}, plain["alternatives"][1]]}
        assert not check.is_valid(condition(interface_type, alternatives))


@pytest.mark.parametrize("interface_type", BEDROCK_TYPES)
def test_bedrock_alternatives_have_no_provider(validators, interface_type):
    choices = {
        "alternatives": [
            {"provider": "amazon_bedrock_runtime", "env": env(("region", "A"))},
            {"env": env(("region", "B"))},
        ]
    }
    assert not validators[interface_type].is_valid(condition(interface_type, choices))


def code_profiles():
    entries = read_yaml(ROOT / "tests/profiles.yaml")
    return [pytest.param(entry, id=entry["id"]) for entry in entries]


@pytest.mark.parametrize("entry", code_profiles())
def test_profiles_written_from_code(validators, entry):
    if entry.get("expect") == "fail":
        assert entry["reason"]
    else:
        assert entry["source"] and entry["code"]
    conditions = entry.get("conditions") or [entry["condition"]]
    results = []
    for item in conditions:
        check = validators.get(item.get("interface", {}).get("type"))
        results.append(check is not None and check.is_valid(item))
    if entry.get("expect") == "fail":
        assert not all(results)
    else:
        assert all(results)


def test_description_examples_are_valid(release, validators):
    spec = release["spec"]
    texts = [entry["description"] for entry in spec["kinds"] + spec["interfaceTypes"]]
    examples = [
        yaml.safe_load(token.content)
        for text in texts
        for token in MarkdownIt().parse(text)
        if token.type == "fence" and token.info == "condition"
    ]
    assert {example["interface"]["type"] for example in examples} == set(ALL_TYPES)
    for example in examples:
        validators[example["interface"]["type"]].validate(example)


def test_readme_examples_pair_code_with_its_profile(release, validators):
    tokens = MarkdownIt().parse((ROOT / "README.md").read_text(encoding="utf-8"))
    blocks = [token for token in tokens if token.type == "fence"]
    assert len(blocks) == 2 * len(EXAMPLES)
    for index, filename in enumerate(EXAMPLES):
        code, output = blocks[2 * index], blocks[2 * index + 1]
        assert code.info in ("python", "go")
        assert output.info == "yaml"
        profile = yaml.safe_load(output.content)
        assert profile == read_yaml(ROOT / "examples" / filename)
        assert profile["extensions"] == [release["metadata"]["id"] + ":" + release["metadata"]["version"]]
        for item in profile["conditions"]:
            validators[item["interface"]["type"]].validate(item)
