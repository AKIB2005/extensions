"""Contract checks for the first vector database extension release."""

import sys
from pathlib import Path

import pytest
import yaml
from jsonschema import Draft202012Validator
from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parents[2]
RELEASE = ROOT / "releases/0.1.0/runtimeconditions.extension.yaml"
SCHEMAS = REPO / "tooling/extension-bindings/model"
KIND = "rc.vector_database"
EXTENSION_ID = (
    "https://runtimeconditions.io/extensions/rc/vector-database/0.1.0/"
    "runtimeconditions.extension.yaml"
)
ALL_TYPES = [
    "pgvector", "qdrant", "pinecone", "weaviate", "milvus", "opensearch", "chroma", "elasticsearch", "mongodb",
    "redis", "azure_ai_search", "any",
]
CONCRETE_TYPES = [name for name in ALL_TYPES if name != "any"]
METRICS = {
    "pgvector": ["cosine", "dot_product", "euclidean", "manhattan", "hamming", "jaccard"],
    "qdrant": ["cosine", "dot_product", "euclidean", "manhattan"],
    "pinecone": ["cosine", "dot_product", "euclidean"],
    "weaviate": ["cosine", "dot_product", "euclidean", "manhattan", "hamming"],
    "milvus": ["cosine", "dot_product", "euclidean", "hamming", "jaccard"],
    "opensearch": ["cosine", "dot_product", "euclidean", "manhattan", "chebyshev", "hamming"],
    "chroma": ["cosine", "dot_product", "euclidean"],
    "elasticsearch": ["cosine", "dot_product", "euclidean", "hamming"],
    "mongodb": ["cosine", "dot_product", "euclidean"],
    "redis": ["cosine", "dot_product", "euclidean"],
    "azure_ai_search": ["cosine", "dot_product", "euclidean", "hamming"],
    "any": ["cosine", "dot_product", "euclidean", "manhattan", "hamming", "jaccard", "chebyshev"],
}
VECTOR_TYPES = {
    "pgvector": ["float32", "float16", "binary"],
    "qdrant": ["float32", "float16", "uint8"],
    "milvus": ["float32", "float16", "bfloat16", "int8", "binary"],
    "opensearch": ["float32", "float16", "int8", "binary"],
    "elasticsearch": ["float32", "int8", "binary", "bfloat16"],
    "mongodb": ["float32", "int8", "binary"],
    "redis": ["float32", "float64", "float16", "bfloat16", "int8", "uint8"],
    "azure_ai_search": ["float32", "float16", "int16", "int8", "binary"],
}
VECTORS_TYPES = [
    "pgvector", "qdrant", "weaviate", "milvus", "opensearch", "elasticsearch", "mongodb", "redis", "azure_ai_search",
    "any",
]
NO_PROVIDER_TYPES = ["pinecone", "azure_ai_search", "any"]
PROVIDER_TYPES = [name for name in ALL_TYPES if name not in NO_PROVIDER_TYPES]
REGION_TYPES = [name for name in ALL_TYPES if name not in ("any", "azure_ai_search")]
PROVIDERS = {
    "pgvector": [
        "amazon_rds", "amazon_aurora", "google_cloud_sql", "google_alloydb",
        "azure_database_for_postgresql", "supabase", "neon",
    ],
    "qdrant": ["qdrant_cloud"],
    "weaviate": ["weaviate_cloud"],
    "milvus": ["zilliz_cloud"],
    "opensearch": ["amazon_opensearch_service", "amazon_opensearch_serverless"],
    "chroma": ["chroma_cloud"],
    "elasticsearch": ["elastic_cloud"],
    "mongodb": ["mongodb_atlas"],
    "redis": ["redis_cloud", "azure_managed_redis", "amazon_memorydb", "amazon_elasticache"],
}
ALL_CAPABILITIES = [
    "hybrid_search", "sparse_vectors", "full_text_search", "namespaces", "multi_tenancy",
    "integrated_embedding", "multi_vector", "reranking", "json_storage", "vector_sets", "dedicated_read_nodes",
]
ENV_PROPERTIES = [
    "url", "host", "port", "apiKey", "user", "password", "database", "tenant", "index", "collection",
    "namespace", "region", "cloudId", "selector",
]
README_CODE_LANGUAGES = {"python", "go", "typescript", "javascript", "java", "rust", "sql"}


def read_yaml(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def schema_id(interface_type, suffix=""):
    return "rc-vector-database-" + interface_type.replace("_", "-") + suffix


def fields_of(interface_type):
    fields = {"dimensions", "metric", "capabilities"}
    if interface_type in VECTOR_TYPES:
        fields.add("vectorType")
    if interface_type in VECTORS_TYPES:
        fields.add("vectors")
    if interface_type in PROVIDER_TYPES:
        fields.add("provider")
    if interface_type in REGION_TYPES:
        fields.add("region")
    if interface_type == "pinecone":
        fields.add("cloud")
    if interface_type == "qdrant":
        fields.add("protocol")
    if interface_type == "weaviate":
        fields.add("modules")
    if interface_type == "elasticsearch":
        fields.add("inferenceEndpoints")
    if interface_type == "redis":
        fields.add("topology")
    return fields


def closed_lists_of(interface_type):
    lists = {"interface.metric": METRICS[interface_type]}
    if interface_type in VECTORS_TYPES:
        lists["interface.vectors[].metric"] = METRICS[interface_type]
    if interface_type in VECTOR_TYPES:
        lists["interface.vectorType"] = VECTOR_TYPES[interface_type]
        if interface_type in VECTORS_TYPES:
            lists["interface.vectors[].vectorType"] = VECTOR_TYPES[interface_type]
    if interface_type == "qdrant":
        lists["interface.protocol"] = ["grpc", "http"]
    if interface_type == "redis":
        lists["interface.topology"] = ["cluster", "sentinel"]
    return lists


@pytest.fixture(scope="module")
def release():
    return read_yaml(RELEASE)


def interface_schema(spec, interface_type):
    [schema] = [entry["schema"] for entry in spec["schemas"] if entry["id"] == schema_id(interface_type)]
    return schema["properties"]["interface"]


class TypeValidator:
    """Checks a Condition the way a profile validator does for one interface type.

    It applies every schema of the type, the closed value lists of the type, and the rule that a field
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
        self.closed = {
            entry["field"]: set(entry["values"])
            for entry in spec["fieldValues"]
            if entry["targetType"] == interface_type
        }

    def closed_values(self, interface):
        for field, allowed in self.closed.items():
            path = field.removeprefix("interface.")
            if path.startswith("vectors[]."):
                name = path.removeprefix("vectors[].")
                items = interface.get("vectors")
                values = [item[name] for item in items if isinstance(item, dict) and name in item] \
                    if isinstance(items, list) else []
            else:
                values = [interface[path]] if path in interface else []
            for value in values:
                if value not in allowed:
                    yield f"{value!r} is not a value of {field} for {self.interface_type}"

    def errors(self, document):
        found = [error.message for validator in self.validators for error in validator.iter_errors(document)]
        interface = document.get("interface") if isinstance(document, dict) else None
        if isinstance(interface, dict):
            for field in interface:
                if field in self.declared_anywhere and field not in self.declared:
                    found.append(f"{field} is not a field of {self.interface_type}")
            found.extend(self.closed_values(interface))
        return found

    def validate(self, document):
        assert self.errors(document) == []

    def is_valid(self, document):
        return not self.errors(document)


@pytest.fixture(scope="module")
def validators(release):
    return {name: TypeValidator(name, release["spec"]) for name in ALL_TYPES}


def condition(interface_type, configuration=None, **fields):
    result = {"kind": KIND, "interface": {"type": interface_type, **fields}}
    if configuration is not None:
        result["configuration"] = configuration
    return result


def env(*pairs):
    return [{"property": prop, "name": name} for prop, name in pairs]


def test_release_identity_and_semantic_schema(release):
    assert release["apiVersion"] == "runtimeconditions.io/v1alpha1"
    assert release["kind"] == "RuntimeConditionsExtensionDefinition"
    assert release["metadata"]["id"] == EXTENSION_ID
    assert release["metadata"]["version"] == "0.1.0"
    assert [kind["name"] for kind in release["spec"]["kinds"]] == [KIND]
    schema = read_yaml(SCHEMAS / "runtimeconditions.extension-semantic.schema.yaml")
    Draft202012Validator(schema).validate(release)


def test_every_node_has_a_description(release):
    sys.path.insert(0, str(REPO / "tooling/common"))
    try:
        from check_extension_pr import definition_problems
    finally:
        sys.path.pop(0)
    assert definition_problems(release) == []


def test_every_interface_type_has_an_interface_and_a_configuration_schema(release):
    spec = release["spec"]
    assert [entry["name"] for entry in spec["interfaceTypes"]] == ALL_TYPES
    assert all(entry["targetKind"] == KIND and entry["description"] for entry in spec["interfaceTypes"])
    ids = {}
    for entry in spec["schemas"]:
        assert entry["appliesToKind"] == KIND
        assert entry["description"]
        Draft202012Validator.check_schema(entry["schema"])
        ids.setdefault(entry["appliesToInterfaceType"], []).append(entry["id"])
    assert set(ids) == set(ALL_TYPES)
    for interface_type, found in ids.items():
        assert sorted(found) == [schema_id(interface_type), schema_id(interface_type, "-configuration")]
    [field] = spec["conditionFields"]
    assert field["name"] == "configuration"
    assert field["appliesToKinds"] == [KIND]
    assert field["appliesToInterfaceTypes"] == ALL_TYPES


def test_interface_fields_match_the_schemas(release):
    spec = release["spec"]
    for entry in spec["interfaceFields"]:
        assert entry["targetKind"] == KIND
        assert entry["description"]
    for interface_type in ALL_TYPES:
        declared = {
            entry["name"]: entry["description"]
            for entry in spec["interfaceFields"]
            if entry["targetType"] == interface_type
        }
        assert set(declared) == fields_of(interface_type)
        interface = interface_schema(spec, interface_type)
        assert interface["required"] == ["type"]
        assert interface["additionalProperties"] is True
        properties = interface["properties"]
        assert set(properties) == set(declared) | {"type"}
        assert properties["type"]["const"] == interface_type
        for name, description in declared.items():
            assert properties[name]["description"] == description


def test_closed_lists_match_the_schema_enums(release):
    spec = release["spec"]
    found = {}
    for entry in spec["fieldValues"]:
        assert entry["targetKind"] == KIND
        assert set(entry["valueDescriptions"]) == set(entry["values"])
        assert all(entry["valueDescriptions"].values())
        found.setdefault(entry["targetType"], {})[entry["field"]] = entry["values"]
    for interface_type in ALL_TYPES:
        expected = closed_lists_of(interface_type)
        assert found[interface_type] == expected
        properties = interface_schema(spec, interface_type)["properties"]
        for field, values in expected.items():
            path = field.removeprefix("interface.")
            if path.startswith("vectors[]."):
                node = properties["vectors"]["items"]["properties"][path.removeprefix("vectors[].")]
            else:
                node = properties[path]
            assert node["enum"] == values


@pytest.mark.parametrize("interface_type", VECTORS_TYPES)
def test_vectors_entries_have_the_vector_fields_of_the_type(release, interface_type):
    vectors = interface_schema(release["spec"], interface_type)["properties"]["vectors"]
    assert vectors["minItems"] == 2
    items = vectors["items"]
    assert items["minProperties"] == 1
    assert items["additionalProperties"] is False
    expected = {"dimensions", "metric"} | ({"vectorType"} if interface_type in VECTOR_TYPES else set())
    assert set(items["properties"]) == expected


@pytest.mark.parametrize("interface_type", ALL_TYPES)
def test_known_values_are_described(release, interface_type):
    spec = release["spec"]
    described = {
        entry["name"]: entry["description"]
        for entry in spec["interfaceFields"]
        if entry["targetType"] == interface_type
    }
    for provider in PROVIDERS.get(interface_type, []):
        assert provider in described["provider"]
    for capability in ALL_CAPABILITIES:
        if capability in described["capabilities"]:
            assert f"{capability} (" in described["capabilities"]
    if interface_type == "any":
        assert all(capability in described["capabilities"] for capability in ALL_CAPABILITIES)
    if interface_type == "pinecone":
        assert all(cloud in described["cloud"] for cloud in ("aws", "gcp", "azure"))


def test_pgvector_does_not_offer_hybrid_search(release):
    spec = release["spec"]
    [description] = [
        entry["description"]
        for entry in spec["interfaceFields"]
        if entry["targetType"] == "pgvector" and entry["name"] == "capabilities"
    ]
    assert "hybrid_search" not in description


@pytest.mark.parametrize("interface_type", ALL_TYPES)
def test_type_alone_is_enough(validators, interface_type):
    validators[interface_type].validate(condition(interface_type))
    validators[interface_type].validate({**condition(interface_type), "name": "vectors", "optional": True})


@pytest.mark.parametrize("interface_type", ALL_TYPES)
def test_every_metric_of_the_type_is_accepted(validators, interface_type):
    check = validators[interface_type]
    for metric in METRICS[interface_type]:
        check.validate(condition(interface_type, dimensions=1536, metric=metric))
    for metric in ("COSINE", "dotproduct", "l2", "ip", "cosinesimil", "", 1):
        assert not check.is_valid(condition(interface_type, metric=metric))


@pytest.mark.parametrize("interface_type", ALL_TYPES)
def test_metrics_of_other_types_are_rejected(validators, interface_type):
    every = set().union(*METRICS.values())
    for metric in sorted(every - set(METRICS[interface_type])):
        assert not validators[interface_type].is_valid(condition(interface_type, metric=metric))


@pytest.mark.parametrize("interface_type", ALL_TYPES)
def test_dimensions_is_a_positive_integer(validators, interface_type):
    check = validators[interface_type]
    check.validate(condition(interface_type, dimensions=1))
    for dimensions in (0, -1, 1.5, "1536", None, True):
        assert not check.is_valid(condition(interface_type, dimensions=dimensions))


@pytest.mark.parametrize("interface_type", sorted(VECTOR_TYPES))
def test_vector_type(validators, interface_type):
    check = validators[interface_type]
    for vector_type in VECTOR_TYPES[interface_type]:
        check.validate(condition(interface_type, vectorType=vector_type))
    for vector_type in ("sparse", "FLOAT32", "float", "vector", ""):
        assert not check.is_valid(condition(interface_type, vectorType=vector_type))
    every = set().union(*VECTOR_TYPES.values())
    for vector_type in sorted(every - set(VECTOR_TYPES[interface_type])):
        assert not check.is_valid(condition(interface_type, vectorType=vector_type))


@pytest.mark.parametrize("interface_type", sorted(set(ALL_TYPES) - set(VECTOR_TYPES)))
def test_vector_type_only_where_declared(validators, interface_type):
    assert not validators[interface_type].is_valid(condition(interface_type, vectorType="float32"))


@pytest.mark.parametrize("interface_type", VECTORS_TYPES)
def test_vectors(validators, interface_type):
    check = validators[interface_type]
    metric = METRICS[interface_type][0]
    first = {"dimensions": 4, "metric": metric}
    if interface_type in VECTOR_TYPES:
        first["vectorType"] = VECTOR_TYPES[interface_type][0]
    check.validate(condition(interface_type, vectors=[first, {"dimensions": 5}], capabilities=["multi_vector"]))
    check.validate(condition(interface_type, vectors=[{"metric": metric}, {"metric": metric}]))
    bad = [
        [],
        [first],
        [first, {}],
        [first, {"name": "text", "dimensions": 5}],
        [first, {"dimensions": 0}],
        [first, {"metric": "not_a_metric"}],
        [first, {"vectorType": "not_a_type"}],
        "dense",
    ]
    for vectors in bad:
        assert not check.is_valid(condition(interface_type, vectors=vectors))
    for top in ({"dimensions": 4}, {"metric": metric}):
        assert not check.is_valid(condition(interface_type, vectors=[first, first], **top))
    if interface_type in VECTOR_TYPES:
        top = {"vectorType": VECTOR_TYPES[interface_type][0]}
        assert not check.is_valid(condition(interface_type, vectors=[first, first], **top))
    else:
        assert not check.is_valid(condition(interface_type, vectors=[first, {"vectorType": "float32"}]))


@pytest.mark.parametrize("interface_type", sorted(set(ALL_TYPES) - set(VECTORS_TYPES)))
def test_vectors_only_where_declared(validators, interface_type):
    vectors = [{"dimensions": 4}, {"dimensions": 5}]
    assert not validators[interface_type].is_valid(condition(interface_type, vectors=vectors))


@pytest.mark.parametrize("interface_type", ALL_TYPES)
def test_capabilities_are_open(validators, interface_type):
    check = validators[interface_type]
    check.validate(condition(interface_type, capabilities=ALL_CAPABILITIES + ["something_new"]))


@pytest.mark.parametrize("interface_type", ALL_TYPES)
@pytest.mark.parametrize(
    "fields",
    [
        {"capabilities": []},
        {"capabilities": ["hybrid_search", "hybrid_search"]},
        {"capabilities": ["Hybrid_Search"]},
        {"capabilities": ["hybrid-search"]},
        {"capabilities": "hybrid_search"},
    ],
)
def test_rejects_bad_capabilities(validators, interface_type, fields):
    assert not validators[interface_type].is_valid(condition(interface_type, **fields))


@pytest.mark.parametrize("interface_type", REGION_TYPES)
def test_region(validators, interface_type):
    check = validators[interface_type]
    for region in ("us-east-1", "eu-central", "westeurope", "gcp-starter"):
        check.validate(condition(interface_type, region=region))
    for region in ("US-EAST-1", "us east 1", "us_east_1", "-us", "", 1):
        assert not check.is_valid(condition(interface_type, region=region))


@pytest.mark.parametrize("interface_type", ["any", "azure_ai_search"])
def test_no_region_and_no_provider(validators, interface_type):
    check = validators[interface_type]
    assert not check.is_valid(condition(interface_type, region="us-east-1"))
    assert not check.is_valid(condition(interface_type, provider="qdrant_cloud"))


@pytest.mark.parametrize("interface_type", PROVIDER_TYPES)
def test_provider_is_open(validators, interface_type):
    check = validators[interface_type]
    for provider in PROVIDERS[interface_type] + ["some_new_service"]:
        check.validate(condition(interface_type, provider=provider))
    for provider in ("", "Amazon_RDS", "amazon-rds", "amazon rds", 3):
        assert not check.is_valid(condition(interface_type, provider=provider))


def test_pinecone_has_cloud_and_no_provider(validators):
    check = validators["pinecone"]
    for cloud in ("aws", "gcp", "azure", "some_new_cloud"):
        check.validate(condition("pinecone", cloud=cloud, region="us-east-1"))
    for cloud in ("AWS", "google-cloud", "", 1):
        assert not check.is_valid(condition("pinecone", cloud=cloud))
    assert not check.is_valid(condition("pinecone", provider="pinecone"))


@pytest.mark.parametrize("interface_type", sorted(set(ALL_TYPES) - {"pinecone"}))
def test_cloud_only_on_pinecone(validators, interface_type):
    assert not validators[interface_type].is_valid(condition(interface_type, cloud="aws"))


def test_qdrant_protocol(validators):
    check = validators["qdrant"]
    for protocol in ("grpc", "http"):
        check.validate(condition("qdrant", protocol=protocol))
    for protocol in ("gRPC", "rest", "https", ""):
        assert not check.is_valid(condition("qdrant", protocol=protocol))


@pytest.mark.parametrize("interface_type", sorted(set(ALL_TYPES) - {"qdrant"}))
def test_protocol_only_on_qdrant(validators, interface_type):
    assert not validators[interface_type].is_valid(condition(interface_type, protocol="grpc"))


def test_weaviate_modules(validators):
    check = validators["weaviate"]
    check.validate(condition("weaviate", modules=["text2vec-openai", "generative-openai", "reranker-cohere"]))
    for modules in ([], ["text2vec-openai", "text2vec-openai"], ["text2vec_openai"], ["Text2vec-openai"],
                    "text2vec-openai", ["-openai"]):
        assert not check.is_valid(condition("weaviate", modules=modules))


@pytest.mark.parametrize("interface_type", sorted(set(ALL_TYPES) - {"weaviate"}))
def test_modules_only_on_weaviate(validators, interface_type):
    assert not validators[interface_type].is_valid(condition(interface_type, modules=["text2vec-openai"]))


def test_elasticsearch_inference_endpoints(validators):
    check = validators["elasticsearch"]
    check.validate(condition("elasticsearch", inferenceEndpoints=[".elser-2-elasticsearch", ".rerank-v1-elasticsearch"]))
    check.validate(condition("elasticsearch", inferenceEndpoints=[".multilingual-e5-small-elasticsearch"]))
    for endpoints in ([], ["my-endpoint"], [".elser-2-elasticsearch", ".elser-2-elasticsearch"], [".ELSER"],
                      ".elser-2-elasticsearch", ["."]):
        assert not check.is_valid(condition("elasticsearch", inferenceEndpoints=endpoints))


@pytest.mark.parametrize("interface_type", sorted(set(ALL_TYPES) - {"elasticsearch"}))
def test_inference_endpoints_only_on_elasticsearch(validators, interface_type):
    endpoints = [".elser-2-elasticsearch"]
    assert not validators[interface_type].is_valid(condition(interface_type, inferenceEndpoints=endpoints))


def test_redis_topology(validators):
    check = validators["redis"]
    for topology in ("cluster", "sentinel"):
        check.validate(condition("redis", topology=topology))
    for topology in ("standalone", "Cluster", "", 1):
        assert not check.is_valid(condition("redis", topology=topology))


@pytest.mark.parametrize("interface_type", sorted(set(ALL_TYPES) - {"redis"}))
def test_topology_only_on_redis(validators, interface_type):
    assert not validators[interface_type].is_valid(condition(interface_type, topology="cluster"))


def test_rules_from_the_code_are_in_the_field_descriptions(release):
    described = {
        (entry["targetType"], entry["name"]): entry["description"] for entry in release["spec"]["interfaceFields"]
    }
    assert "the query wins" in described[("pgvector", "metric")]
    assert "more than one metric" in described[("pgvector", "metric")]
    assert "scan_factor" in described[("pinecone", "capabilities")]
    assert "deployment_type" in described[("pinecone", "cloud")]
    assert '"bit" field is hamming' in described[("elasticsearch", "metric")]
    assert "BinData" in described[("mongodb", "vectorType")]
    assert "also when that is float32" in described[("qdrant", "vectorType")]


@pytest.mark.parametrize("interface_type", ALL_TYPES)
def test_schema_checks_its_own_type(validators, interface_type):
    other = "pgvector" if interface_type != "pgvector" else "qdrant"
    assert not validators[interface_type].is_valid(condition(other))
    assert not validators[interface_type].is_valid({"kind": "rc.model", "interface": {"type": interface_type}})


def test_fields_from_other_extensions_are_allowed(validators):
    validators["qdrant"].validate({**condition("qdrant", replicas=3), "replicas": 3})


@pytest.mark.parametrize("interface_type", ALL_TYPES)
def test_configuration_shape(release, interface_type):
    spec = release["spec"]
    [schema] = [
        entry["schema"]
        for entry in spec["schemas"]
        if entry["id"] == schema_id(interface_type, "-configuration")
    ]
    assert schema["properties"]["configuration"]["$ref"] == "#/$defs/configuration"
    definitions = schema["$defs"]
    plain, choices = definitions["configuration"]["oneOf"]
    assert plain["required"] == ["env"] and plain["additionalProperties"] is False
    assert choices["required"] == ["alternatives"] and choices["additionalProperties"] is False
    alternatives = choices["properties"]["alternatives"]
    assert alternatives["minItems"] == 2
    item = alternatives["items"]
    assert item["required"] == ["env"] and item["additionalProperties"] is False
    expected = {"env", "provider"} if interface_type in PROVIDER_TYPES else {"env"}
    if interface_type == "any":
        expected = {"env", "type"}
        assert item["properties"]["type"]["enum"] == CONCRETE_TYPES
    assert set(item["properties"]) == expected
    assert ("if" in schema) == (interface_type in PROVIDER_TYPES)
    env_input = definitions["envInput"]
    assert env_input["required"] == ["property", "name"]
    assert env_input["additionalProperties"] is False
    assert set(env_input["properties"]) == {"property", "name", "sensitive", "required"}
    for prop in ENV_PROPERTIES:
        assert prop in env_input["properties"]["property"]["description"]
    env_list = definitions["envList"]
    assert env_list["minItems"] == 1 and env_list["uniqueItems"] is True


@pytest.mark.parametrize("interface_type", ALL_TYPES)
def test_configuration_accepts_any_setting(validators, interface_type):
    entries = [
        {"property": prop, "name": "VECTOR_" + prop.upper(), "sensitive": prop in ("apiKey", "password"),
         "required": True}
        for prop in ENV_PROPERTIES + ["someNewSetting"]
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
        {"env": [{"property": "url"}]},
        {"env": [{"name": "QDRANT_URL"}]},
        {"env": [{"property": "Url", "name": "QDRANT_URL"}]},
        {"env": [{"property": "api_key", "name": "QDRANT_API_KEY"}]},
        {"env": [{"property": "url", "name": ""}]},
        {"env": [{"property": "url", "name": "1URL"}]},
        {"env": [{"property": "url", "name": "QDRANT URL"}]},
        {"env": [{"property": "url", "name": "qdrant.url"}]},
        {"env": [{"property": "url", "name": "QDRANT_URL", "value": "http://localhost:6333"}]},
        {"env": [{"property": "apiKey", "name": "QDRANT_API_KEY", "sensitive": "yes"}]},
        {"env": [{"property": "apiKey", "name": "QDRANT_API_KEY", "required": "yes"}]},
        {"env": env(("url", "QDRANT_URL"), ("url", "QDRANT_URL"))},
        {"env": env(("url", "QDRANT_URL")), "alternatives": []},
        {"alternatives": [{"env": env(("url", "QDRANT_URL"))}]},
        {"alternatives": [{"env": env(("url", "A"))}, {"env": []}]},
        {"alternatives": [{"env": env(("url", "A"))}, {"provider": "qdrant_cloud"}]},
        {"url": "QDRANT_URL"},
        ["QDRANT_URL"],
        "QDRANT_URL",
    ],
)
def test_configuration_rejects_bad_shapes(validators, interface_type, configuration):
    assert not validators[interface_type].is_valid(condition(interface_type, configuration))


@pytest.mark.parametrize("interface_type", PROVIDER_TYPES)
def test_provider_is_said_in_one_place(validators, interface_type):
    check = validators[interface_type]
    service = PROVIDERS[interface_type][0]
    choices = {
        "alternatives": [
            {"provider": service, "env": env(("url", "CLOUD_URL"), ("apiKey", "CLOUD_API_KEY"))},
            {"env": env(("url", "LOCAL_URL"))},
        ]
    }
    check.validate(condition(interface_type, choices))
    assert not check.is_valid(condition(interface_type, choices, provider=service))
    plain = {"alternatives": [{"env": env(("url", "A"))}, {"env": env(("url", "B"))}]}
    check.validate(condition(interface_type, plain, provider=service))
    for bad in ("", "Qdrant Cloud", "qdrant-cloud"):
        alternatives = {"alternatives": [{"provider": bad, "env": env(("url", "A"))}, plain["alternatives"][1]]}
        assert not check.is_valid(condition(interface_type, alternatives))


def test_alternatives_of_any_name_their_store(validators):
    check = validators["any"]
    choices = {
        "alternatives": [
            {"type": "redis", "env": env(("url", "REDIS_CONNECTION_STRING"))},
            {"type": "azure_ai_search", "env": env(("url", "AZURE_AI_SEARCH_ENDPOINT"))},
            {"env": env(("url", "OTHER_URL"))},
        ]
    }
    check.validate(condition("any", choices))
    for name in CONCRETE_TYPES:
        check.validate(condition("any", {"alternatives": [{"type": name, "env": env(("url", "A"))},
                                                          {"env": env(("url", "B"))}]}))
    selector = {"alternatives": [
        {"type": "pinecone", "env": env(("selector", "VECTOR_STORE"), ("apiKey", "PINECONE_API_KEY"))},
        {"type": "qdrant", "env": env(("selector", "VECTOR_STORE"), ("url", "QDRANT_URL"))},
    ]}
    check.validate(condition("any", selector))
    for bad in ("any", "elastic", "Pinecone", "", 1):
        alternatives = {"alternatives": [{"type": bad, "env": env(("url", "A"))}, {"env": env(("url", "B"))}]}
        assert not check.is_valid(condition("any", alternatives))


@pytest.mark.parametrize("interface_type", CONCRETE_TYPES)
def test_only_alternatives_of_any_take_a_type(validators, interface_type):
    choices = {"alternatives": [{"type": interface_type, "env": env(("url", "A"))}, {"env": env(("url", "B"))}]}
    assert not validators[interface_type].is_valid(condition(interface_type, choices))


@pytest.mark.parametrize("interface_type", NO_PROVIDER_TYPES)
def test_alternatives_have_no_provider_without_a_provider_field(validators, interface_type):
    choices = {
        "alternatives": [
            {"provider": "pinecone", "env": env(("apiKey", "A"))},
            {"env": env(("apiKey", "B"))},
        ]
    }
    assert not validators[interface_type].is_valid(condition(interface_type, choices))


def code_profiles():
    path = ROOT / "tests/profiles.yaml"
    if not path.exists():
        return [pytest.param(None, id="profiles-yaml-missing")]
    return [pytest.param(entry, id=str(entry["id"])) for entry in read_yaml(path)]


@pytest.mark.parametrize("entry", code_profiles())
def test_profiles_written_from_code(validators, entry):
    assert entry is not None, "tests/profiles.yaml is missing"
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


def test_profiles_cover_every_type():
    entries = read_yaml(ROOT / "tests/profiles.yaml")
    ids = [entry["id"] for entry in entries]
    assert len(ids) == len(set(ids))
    passing = [entry for entry in entries if entry.get("expect") != "fail"]
    types = {
        item["interface"]["type"]
        for entry in passing
        for item in entry.get("conditions") or [entry["condition"]]
    }
    assert types == set(ALL_TYPES)
    assert any(entry.get("expect") == "fail" for entry in entries)


def description_examples(release):
    spec = release["spec"]
    texts = [entry["description"] for entry in spec["kinds"] + spec["interfaceTypes"]]
    return [
        yaml.safe_load(token.content)
        for text in texts
        for token in MarkdownIt().parse(text)
        if token.type == "fence" and token.info == "condition"
    ]


def test_description_examples_are_valid(release, validators):
    examples = description_examples(release)
    assert {example["interface"]["type"] for example in examples} == set(ALL_TYPES)
    for example in examples:
        assert example["kind"] == KIND
        validators[example["interface"]["type"]].validate(example)


def test_every_type_description_has_an_example(release):
    for entry in release["spec"]["interfaceTypes"]:
        fences = [token for token in MarkdownIt().parse(entry["description"]) if token.type == "fence"]
        assert 1 <= len(fences) <= 2, entry["name"]
        assert all(token.info == "condition" for token in fences)
        assert entry["description"].count("Example: ") == len(fences), entry["name"]


def example_files():
    return sorted((ROOT / "examples").glob("*.yaml"))


def test_examples_are_valid_profiles(release, validators):
    files = example_files()
    assert files
    for path in files:
        profile = read_yaml(path)
        assert profile["apiVersion"] == "runtimeconditions.io/v1alpha1"
        assert profile["kind"] == "RuntimeConditionsProfile"
        assert profile["extensions"] == [release["metadata"]["id"] + ":" + release["metadata"]["version"]]
        names = [item.get("name") for item in profile["conditions"]]
        if len(names) > 1:
            assert all(names) and len(set(names)) == len(names), path.name
        for item in profile["conditions"]:
            validators[item["interface"]["type"]].validate(item)


def test_readme_examples_pair_code_with_its_profile(validators):
    tokens = MarkdownIt().parse((ROOT / "README.md").read_text(encoding="utf-8"))
    blocks = [token for token in tokens if token.type in ("fence", "code_block")]
    assert len(blocks) >= 2 and len(blocks) % 2 == 0
    examples = {path.name: read_yaml(path) for path in example_files()}
    shown = []
    for code, output in zip(blocks[::2], blocks[1::2]):
        assert code.info in README_CODE_LANGUAGES
        assert output.info == "yaml"
        profile = yaml.safe_load(output.content)
        matches = [name for name, example in examples.items() if example == profile]
        assert matches, "a README profile is not one of the files in examples/"
        shown.extend(matches)
        for item in profile["conditions"]:
            validators[item["interface"]["type"]].validate(item)
    assert sorted(shown) == sorted(examples)
