# Vector database extension

Use this extension when your workload keeps vectors in a vector database and
searches them. A vector is a list of numbers that stands for a text, a picture
or another item. RAG services and agents use a vector database to find the
texts that are closest to a question.

The profile comes from the code. A Condition of kind `rc.vector_database` says
what your code does: which database API it uses, and what it fixes itself, such
as the size of the vectors, the way to compare them, or the managed service.
Anything the code leaves open stays out of the Condition, and the platform
decides it.

Your code is written for the API of one database. Code written for Qdrant
cannot talk to Pinecone, and code that sends SQL to PostgreSQL cannot talk to
Milvus. That API is the interface type. Some APIs are offered by more than one
service (Zilliz Cloud runs Milvus, Amazon OpenSearch Service runs OpenSearch,
and Valkey with Valkey Search speaks the Redis vector API, for example), so the
interface type says how your code talks to the database, not who runs it.

The first release is [`0.1.0`](releases/0.1.0/runtimeconditions.extension.yaml).
The [Sources](#sources) section lists the SDK code and documents that every
rule and every example below was checked against.

## When to add a Condition

Add one Condition for each vector database that your workload talks to over
the network. If there is more than one, give each Condition a name.

Do not add a Condition when the code runs the vector store inside its own
process. There is no server, so the platform has nothing to give. These clients
run inside the process:

| Database | Code that runs the store inside the process |
| --- | --- |
| Chroma | `chromadb.PersistentClient(...)`, `chromadb.EphemeralClient()`, `chromadb.Client()` |
| Qdrant | `QdrantClient(":memory:")`, `QdrantClient(path=...)`, Qdrant Edge (`EdgeShard`) |
| Milvus | Milvus Lite: `MilvusClient("./milvus_demo.db")`, any address that ends in `.db` |
| Weaviate | embedded Weaviate: `weaviate.connect_to_embedded()` |

An embedding model that turns text into vectors is not part of this extension.
When your code calls one, such as the OpenAI Embeddings API, describe it with
its own Condition from the [model extension](../model/README.md).

## Interface types

| Interface type | API |
| --- | --- |
| `pgvector` | PostgreSQL with the pgvector extension, used through SQL |
| `qdrant` | the Qdrant API, over HTTP or gRPC |
| `pinecone` | the Pinecone API |
| `weaviate` | the Weaviate API |
| `milvus` | the Milvus API, which Zilliz Cloud also offers |
| `opensearch` | OpenSearch vector search, which Amazon OpenSearch Service and Amazon OpenSearch Serverless also offer |
| `chroma` | the Chroma API, on a Chroma server or on Chroma Cloud |
| `elasticsearch` | Elasticsearch vector search, which Elastic Cloud also offers |
| `mongodb` | MongoDB Vector Search, on MongoDB Atlas, Atlas Local or self-managed MongoDB |
| `redis` | the Redis Query Engine vector API, which Redis 8, Redis Stack, Valkey with Valkey Search and managed Redis services offer |
| `azure_ai_search` | the Azure AI Search API |
| `any` | the code needs a vector database, but does not fix which one |

### How to tell the types apart in code

A profiler finds the type from the package that the code imports, the client
that it makes, or the SQL that it sends:

| Type | What the code shows |
| --- | --- |
| `pgvector` | SQL that uses pgvector: `CREATE EXTENSION vector`, a column of type `vector(n)`, `halfvec(n)`, `bit(n)` or `sparsevec(n)`, or a distance operator such as `<->`, `<=>` or `<#>`. Often also a pgvector package: `pgvector` (Python, npm, Rust), `com.pgvector:pgvector` (Java) or `github.com/pgvector/pgvector-go`. It talks through any Postgres driver. |
| `qdrant` | `QdrantClient` from `qdrant-client` (Python), `@qdrant/js-client-rest` or `@qdrant/js-client-grpc`, `github.com/qdrant/go-client`, the Java client from `io.qdrant`, or the `qdrant-client` crate (Rust). |
| `pinecone` | `Pinecone` from `pinecone` (Python) or `@pinecone-database/pinecone`, `github.com/pinecone-io/go-pinecone`, the Java client from `io.pinecone`, or the `pinecone-sdk` crate (Rust). |
| `weaviate` | `weaviate.connect_to_...` from `weaviate-client` (Python), `@weaviate/node`, `github.com/weaviate/weaviate-go-client`, or `io.weaviate:client6` (Java). |
| `milvus` | `MilvusClient` from `pymilvus`, `@zilliz/milvus2-sdk-node`, `github.com/milvus-io/milvus/client`, `MilvusClientV2` from `io.milvus` (Java), or the `milvus-sdk-rust` crate. |
| `opensearch` | an OpenSearch client (`opensearch-py`, `@opensearch-project/opensearch`, `opensearch-go`, `opensearch-java`, the `opensearch` crate) used with a `knn_vector` field, or with a `knn`, `neural` or `hybrid` query. OpenSearch used only for text search is not a vector database. |
| `chroma` | `HttpClient` or `CloudClient` from `chromadb` (Python), `ChromaClient` or `CloudClient` from `chromadb` (npm), or `ChromaHttpClient` from the `chroma` crate (Rust). |
| `elasticsearch` | an Elasticsearch client (`elasticsearch` for Python, `@elastic/elasticsearch`, `github.com/elastic/go-elasticsearch`, `co.elastic.clients:elasticsearch-java`, the `elasticsearch` crate) used with a `dense_vector`, `sparse_vector`, `semantic_text` or `rank_vectors` field, or with a `knn`, `semantic` or `sparse_vector` query. Elasticsearch used only for text search is not a vector database. |
| `mongodb` | a MongoDB driver (`pymongo`, `mongodb` for Node.js, `go.mongodb.org/mongo-driver`, the Java driver from `org.mongodb`, the `mongodb` crate) used with a search index of type `vectorSearch` or a `$vectorSearch` stage. |
| `redis` | a Redis client (`redis` for Python, `redis` or `@redis/search` for Node.js, `github.com/redis/go-redis`, Jedis, NRedisStack, the `redis` crate) or redisvl, used with `FT.CREATE` and a `VECTOR` field, a `KNN` query, `FT.HYBRID`, or the vector set commands `VADD` and `VSIM`. |
| `azure_ai_search` | `SearchClient` or `SearchIndexClient` from `azure-search-documents` (Python, Java), `@azure/search-documents` or `Azure.Search.Documents` (.NET), with a vector field or a vector query. |
| `any` | a store that the code does not make itself: a parameter or field of an abstract type such as `VectorStore` (LangChain, Spring AI), `BasePydanticVectorStore` (LlamaIndex) or `VectorStoreCollection` (Semantic Kernel), or a switch that picks one of several stores at run time. |

Many Go modules end their path in a major version, and this table leaves that
part out. For example, the real paths are
`github.com/milvus-io/milvus/client/v3`,
`github.com/weaviate/weaviate-go-client/v6` (or `/v5`),
`github.com/pinecone-io/go-pinecone/v8`,
`github.com/elastic/go-elasticsearch/v9`, `go.mongodb.org/mongo-driver/v2` and
`github.com/redis/go-redis/v9`. So match the start of the path, not the whole
path.

Code that makes a wrapper for one store uses the type of that store, even when
the wrapper comes from LangChain, LlamaIndex or another library.
`PGVectorStore` (from `langchain-postgres`, `@langchain/pgvector` or LlamaIndex)
is `pgvector`. `QdrantVectorStore` is `qdrant`. `PineconeVectorStore` is
`pinecone`. `ElasticsearchStore` is `elasticsearch`. `MongoDBAtlasVectorSearch`
is `mongodb`. `RedisVectorStore` and redisvl `SearchIndex` are `redis`.
`AzureSearch` (LangChain) and `AzureAISearchVectorStore` (LlamaIndex) are
`azure_ai_search`. Use `any` only when the code really leaves the store open.

Two look-alikes are not these types. Amazon OpenSearch Service is not
Elasticsearch: use `opensearch`. Amazon DocumentDB and Azure DocumentDB
(formerly Azure Cosmos DB for MongoDB vCore) are not `mongodb`: their code
makes indexes with `vectorOptions` or `cosmosSearchOptions`, which MongoDB
Vector Search does not use.

## Interface fields

Every field except `type` is optional. Write a field only when the code shows
it.

| Field | Types | What it says |
| --- | --- | --- |
| `dimensions` | all | How many numbers each vector has. |
| `metric` | all | How the database compares vectors. |
| `vectorType` | all except `pinecone`, `weaviate`, `chroma` and `any` | The type of each number in a vector. |
| `vectors` | all except `pinecone` and `chroma` | The `dimensions`, `metric` and `vectorType` of each vector, when each item has several vectors. |
| `capabilities` | all | Database features that the code uses. |
| `provider` | all except `pinecone`, `azure_ai_search` and `any` | The managed service, when the code fixes it. |
| `cloud` | `pinecone` | The cloud that the index runs in. |
| `region` | all except `azure_ai_search` and `any` | The cloud region, when the code writes it in. |
| `protocol` | `qdrant` | Whether the code talks gRPC or HTTP. |
| `modules` | `weaviate` | The Weaviate modules that the code uses. |
| `inferenceEndpoints` | `elasticsearch` | The preconfigured inference endpoints that the code names. |
| `topology` | `redis` | Whether the client is a cluster client or a sentinel client. |

The interface accepts fields from other extensions too.

### dimensions

`dimensions` is how many numbers each vector has. Write it only when the code
writes the number, for example:

- `vector(1536)` in SQL, or `VECTOR(1536)` in SQLAlchemy, for `pgvector`;
- `VectorParams(size=1536, ...)` for `qdrant`;
- `"dimension": 1024` on a `dense_vector` field, or `dimension=1024`, for
  `pinecone`;
- `text2vec_openai(dimensions=1024)` on a vectorizer module for `weaviate`;
- `dim=768` on a vector field for `milvus`;
- `"dimension": 768` on a `knn_vector` field for `opensearch`;
- `dims` on a `dense_vector` field for `elasticsearch`;
- `numDimensions` on a `vector` field of a `vectorSearch` index for `mongodb`;
- `DIM` on a `VECTOR` field, or `dims` in a redisvl schema, for `redis`;
- `vector_search_dimensions=1536` on a vector field for `azure_ai_search`.

Leave it out when the code only searches, or when the size comes from the
embedding model at run time, as in
`VectorParams(size=client.get_embedding_size(model_name), ...)`. A Chroma
collection has no size setting at all: it takes the size of the first vectors
added to it. An Elasticsearch `dense_vector` field without `dims` does the
same. A size that a wrapper sets by default, such as 1536 in the LlamaIndex
Redis schema, is a default, so it is not written.

### metric

`metric` is how the database compares two vectors. Each type allows only the
values that its database knows. This table shows how the code writes each
value:

| `metric` | `pgvector` | `qdrant` | `pinecone` | `weaviate` | `milvus` | `opensearch` | `chroma` |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `cosine` | `<=>`, `vector_cosine_ops` | `Distance.COSINE` | `"cosine"` | `"cosine"` | `"COSINE"` | `"cosinesimil"` | `"cosine"` |
| `dot_product` | `<#>`, `vector_ip_ops` | `Distance.DOT` | `"dotproduct"` | `"dot"` | `"IP"` | `"innerproduct"` | `"ip"` |
| `euclidean` | `<->`, `vector_l2_ops` | `Distance.EUCLID` | `"euclidean"` | `"l2-squared"` | `"L2"` | `"l2"` | `"l2"` |
| `manhattan` | `<+>`, `vector_l1_ops` | `Distance.MANHATTAN` | | `"manhattan"` | | `"l1"` | |
| `hamming` | `<~>`, `bit_hamming_ops` | | | `"hamming"` | `"HAMMING"` | `"hamming"` | |
| `jaccard` | `<%>`, `bit_jaccard_ops` | | | | `"JACCARD"` | | |
| `chebyshev` | | | | | | `"linf"` | |

| `metric` | `elasticsearch` | `mongodb` | `redis` | `azure_ai_search` |
| --- | --- | --- | --- | --- |
| `cosine` | `"cosine"` | `"cosine"` | `COSINE` | `"cosine"` |
| `dot_product` | `"dot_product"`, `"max_inner_product"` | `"dotProduct"` | `IP` | `"dotProduct"` |
| `euclidean` | `"l2_norm"` | `"euclidean"` | `L2` | `"euclidean"` |
| `hamming` | `"l2_norm"` on a field with `element_type` `"bit"` | | | `"hamming"` |

`any` allows all seven values. In `pgvector`, the metric shows in the SQL
operator, in the index operator class, or in an ORM method such as
`cosine_distance` or `l2_distance`. In OpenSearch it is `space_type`, and in
Chroma it is `space` (or the older metadata key `hnsw:space`). In
Elasticsearch and MongoDB it is `similarity`, in Redis `DISTANCE_METRIC`, and
in Azure AI Search the `metric` of the algorithm that the vector field uses
through its vector search profile.

In `pgvector`, the query decides the metric, because the operator in the query
decides the order of the results:

1. If every query on a column uses the same operator or ORM method, write that
   metric.
2. If the queries on one column use more than one metric, leave `metric` out.
   For example, a Hamming search on `binary_quantize(embedding)` followed by a
   `<=>` re-rank, or `<=>` in one place and `<->` in another.
3. If no query is visible, use the index operator class, such as
   `vector_cosine_ops`, or the `DistanceStrategy` of the wrapper.
4. If the index operator class and the query do not match, the query wins.

A wrapper that always sorts by one operator writes the metric for you. For
example, LlamaIndex `PGVectorStore` has no metric setting and always sorts by
`cosine_distance`, so its metric is `cosine`.

Write `metric` only when the code writes it. Many databases, SDKs and wrappers
have a default metric, such as cosine in Elasticsearch and Azure AI Search, or
`DistanceFunction.DEFAULT` in Semantic Kernel. Never fill in that default: if
the code does not write a metric, leave `metric` out.

### vectorType

`vectorType` is the type of each number in a vector. Write it only when the
code writes it:

| `vectorType` | `pgvector` | `qdrant` | `milvus` | `opensearch` |
| --- | --- | --- | --- | --- |
| `float32` | `vector` column | `Datatype.FLOAT32` | `DataType.FLOAT_VECTOR` | `data_type` `"float"` |
| `float16` | `halfvec` column | `Datatype.FLOAT16` | `DataType.FLOAT16_VECTOR` | `data_type` `"half_float"` |
| `bfloat16` | | | `DataType.BFLOAT16_VECTOR` | |
| `int8` | | | `DataType.INT8_VECTOR` | `data_type` `"byte"` |
| `uint8` | | `Datatype.UINT8` | | |
| `binary` | `bit` column | | `DataType.BINARY_VECTOR` | `data_type` `"binary"` |

| `vectorType` | `elasticsearch` | `mongodb` | `redis` | `azure_ai_search` |
| --- | --- | --- | --- | --- |
| `float32` | `element_type` `"float"` | BinData `float32` vector | `TYPE FLOAT32` | `Collection(Edm.Single)` |
| `float64` | | | `TYPE FLOAT64` | |
| `float16` | | | `TYPE FLOAT16` | `Collection(Edm.Half)` |
| `bfloat16` | `element_type` `"bfloat16"` | | `TYPE BFLOAT16` | |
| `int16` | | | | `Collection(Edm.Int16)` |
| `int8` | `element_type` `"byte"` | BinData `int8` vector | `TYPE INT8` | `Collection(Edm.SByte)` |
| `uint8` | | | `TYPE UINT8` | |
| `binary` | `element_type` `"bit"` | BinData `packed_bit` vector | | `Collection(Edm.Byte)` with the encoding `packedBit` |

Write `vectorType` whenever the code names the number type, also when that is
`float32`. A pgvector `vector(1536)` column names it, so write `float32`.

In `mongodb`, write `vectorType` only when the code that inserts data packs the
vectors as BinData vectors, such as `Binary.fromInt8Array` in Node.js or
`BinaryVectorDtype.INT8` in Python. A plain list of numbers gets no
`vectorType`. In `azure_ai_search`, do not write it when a wrapper picks the
field type. A Semantic Kernel `VectorStoreField` with `type="float"` names the
number type, so it is `float32`. Quantization or compression of an index, such as MongoDB
`quantization` or the Redis vector set options `Q8` and `BIN`, is not a
`vectorType`.

Sparse vectors are not a `vectorType`. Write the capability `sparse_vectors`
instead.

### vectors

Some code keeps several vectors for each item, such as Qdrant named vectors or
several vector fields in one Milvus collection. Each vector can have its own
size and metric, so one `dimensions` and one `metric` cannot describe them.
Then write `vectors`: a list with one entry for each vector, each with its own
`dimensions`, `metric` and `vectorType`. The list has at least two entries.
`vectors` is never used together with `dimensions`, `metric` or `vectorType` at
the top of the interface. Vector names are not written.

### capabilities

`capabilities` lists the database features that the code uses, each value once.
The list is open: any value in lower case words joined by `_` is accepted, so
code can ask for something new before this extension knows about it. A platform
that does not know a value reports that it cannot meet it. These values are
known:

| Value | The code | Known on |
| --- | --- | --- |
| `hybrid_search` | sends one query that mixes vector search with keyword or sparse search and joins the results, such as Qdrant `prefetch` with `RrfQuery`, Weaviate `query.hybrid`, Milvus `hybrid_search` with `RRFRanker`, an OpenSearch `hybrid` query, Chroma `Rrf`, an Elasticsearch `rrf` retriever, MongoDB `$rankFusion`, Redis `FT.HYBRID`, or Azure AI Search `search_text` together with `vector_queries` | all except `pgvector` |
| `sparse_vectors` | stores vectors that keep only their non-zero numbers, such as a `sparsevec` column, Qdrant `SparseVectorParams`, a Pinecone `sparse_vector` field, Milvus `SPARSE_FLOAT_VECTOR` or an Elasticsearch `sparse_vector` field | all except `weaviate`, `mongodb`, `redis` and `azure_ai_search` |
| `full_text_search` | asks the database for keyword search, such as BM25: a Pinecone field with `full_text_search`, a Milvus `FunctionType.BM25` function, Weaviate `query.bm25`, a MongoDB `$search` stage, or a Redis text query on a `TEXT` field | `qdrant`, `pinecone`, `weaviate`, `milvus`, `elasticsearch`, `mongodb`, `redis`, `any` |
| `namespaces` | splits the data of one index into named parts, such as `namespace=` in Pinecone | `pinecone`, `any` |
| `multi_tenancy` | asks the database to keep the data of each tenant apart, such as `Configure.multi_tenancy(enabled=True)` in Weaviate, or a Qdrant payload index with `is_tenant=True` | `qdrant`, `weaviate`, `milvus`, `any` |
| `integrated_embedding` | lets the database turn text into vectors itself, such as a Pinecone field with `embed`, a Weaviate vectorizer module, a Milvus `FunctionType.TEXTEMBEDDING` function, an OpenSearch `neural` query, an Elasticsearch `semantic_text` field, a MongoDB `autoEmbed` field, or an Azure AI Search vectorizer | all except `pgvector`, `chroma` and `redis` |
| `multi_vector` | keeps a list of vectors for one item: each vector of the question is compared with every vector of the item, and the best matches are added up, such as Qdrant `MultiVectorConfig` or an Elasticsearch `rank_vectors` field | `qdrant`, `weaviate`, `milvus`, `elasticsearch`, `any` |
| `reranking` | asks the database to reorder search results with a reranking model, such as Pinecone `rerank=`, a Weaviate reranker module with `rerank=`, the Elasticsearch `text_similarity_reranker` retriever, the MongoDB `$rerank` stage, or the Azure AI Search semantic ranker | `pinecone`, `weaviate`, `elasticsearch`, `mongodb`, `azure_ai_search`, `any` |
| `json_storage` | makes a Redis index that reads JSON documents, such as `IndexType.JSON` or `ON JSON`, so the server needs the JSON data type | `redis`, `any` |
| `vector_sets` | uses Redis vector sets, a separate set of commands in Redis 8, such as `VADD` and `VSIM` | `redis`, `any` |
| `dedicated_read_nodes` | sends Pinecone queries with `scan_factor` or `max_candidates`, which work only on an index with dedicated read nodes | `pinecone`, `any` |

The Condition lists every capability that any path of the code uses.

Some capabilities need a closer look:

- `hybrid_search` on `elasticsearch` is an `rrf` or `linear` retriever, a
  top-level `knn` next to a `query`, a `bool` query that joins a text query,
  such as `match`, and a `knn` or `semantic` query, or `hybrid=True` in a
  LangChain strategy. The text query inside such a query is part of
  `hybrid_search`, so it does not also count as `full_text_search`. On
  `elasticsearch`, `full_text_search` is `BM25Strategy`, or a search with a text
  query and no vector part.
- The Semantic Kernel MongoDB `hybrid_search` method runs only
  `$vectorSearch`, so it is not `hybrid_search`.
- On `redis`, a `TEXT` field alone is not `full_text_search`. The code must
  also send a text query.
- On `azure_ai_search`, `reranking` is the semantic ranker: `query_type`
  semantic or `SearchQueryType.Semantic`. A `SemanticConfiguration` that no
  query uses does not count.
- On `pinecone`, do not write `dedicated_read_nodes` from `read_capacity` in
  code that creates or configures an index. That is about size and cost.

Do not write `hybrid_search` on `pgvector`. Hybrid search with pgvector is
plain SQL: Postgres full-text search (`to_tsvector`, `ts_rank_cd`) next to a
vector operator. Postgres does that itself, so every Postgres with pgvector can
do it. This is a rule for the profiler: validation does not check it, because
`capabilities` is an open list.

### provider, cloud and region

Write `provider` when the code ties itself to one managed service: a host name
of that service written in the code, or a helper or client that reaches only
that service, such as `connect_to_weaviate_cloud` or `CloudClient`. Write it
even when the address itself comes from the environment, for example
`connect_to_weaviate_cloud(cluster_url=os.environ["WEAVIATE_URL"], ...)`. Leave
it out when nothing in the code ties it to one service, for example when the
code only reads an address from the environment and passes it to a client that
works with any server. `provider` is an open value in lower case words joined
by `_`. These values are known:

| Type | Known values | The code shows it with |
| --- | --- | --- |
| `pgvector` | `amazon_rds`, `amazon_aurora`, `google_cloud_sql`, `google_alloydb`, `azure_database_for_postgresql`, `supabase`, `neon` | a host name of the service written in the code, such as one that ends in `.rds.amazonaws.com` |
| `qdrant` | `qdrant_cloud` | an address written in the code that ends in `.cloud.qdrant.io` |
| `weaviate` | `weaviate_cloud` | `connect_to_weaviate_cloud` (Python), `connectToWeaviateCloud` (TypeScript, Java) or `NewWeaviateCloud` (Go) |
| `milvus` | `zilliz_cloud` | an address written in the code that ends in `.zillizcloud.com` |
| `opensearch` | `amazon_opensearch_service`, `amazon_opensearch_serverless` | the AWS signing service name `"es"` or `"aoss"`, or an address written in the code that ends in `.es.amazonaws.com` or `.aoss.amazonaws.com` |
| `chroma` | `chroma_cloud` | `CloudClient` (Python, TypeScript) or `ChromaHttpClient::cloud` (Rust) |
| `elasticsearch` | `elastic_cloud` | `cloud_id=` (Python), `es_cloud_id=` (LangChain, LlamaIndex), `cloud: {id: ...}` or `serverMode: 'serverless'` (JavaScript), `WithCloudID` or `Config.CloudID` (Go), `Transport::cloud` (Rust), or an address written in the code that ends in `.elastic.cloud`, `.cloud.es.io` or `.elastic-cloud.com` |
| `mongodb` | `mongodb_atlas` | a host written in the code that ends in `.mongodb.net` |
| `redis` | `redis_cloud`, `azure_managed_redis`, `amazon_memorydb`, `amazon_elasticache` | a host written in the code that ends in `.db.redis.io`, `.cloud.rlrcp.com`, `.cloud.redis.io`, `.cloud.redislabs.com` or `.redislabs.com` (Redis Cloud), `.redis.azure.net` or `.redisenterprise.cache.azure.net` (Azure Managed Redis), `.memorydb.<region>.amazonaws.com` or `.cache.amazonaws.com`, or an IAM token signed for `memorydb` or `elasticache` |

For `pgvector`, `CREATE EXTENSION pg_diskann`, or an index `USING diskann`, also
ties the code to `azure_database_for_postgresql`. For `mongodb`, a class name
with Atlas in it, the `mongodb+srv` scheme alone, or the Atlas Local image is
not a sign of `mongodb_atlas`.

Pinecone runs only as a managed service, so `pinecone` has no `provider`.
Instead, `cloud` says which cloud the index runs in (known values `aws`, `gcp`
and `azure`), from `ServerlessSpec(cloud="aws", ...)` or
`deployment={"deployment_type": "managed", "cloud": "aws", ...}`. Write `cloud`
and `region` only when the code writes them. When the code creates an index
with no `deployment`, the SDK picks `aws` and `us-east-1`, which is a default,
so leave both out. A BYOC deployment gives only an environment id, and
`PodSpec(environment=...)` gives an environment name, so neither gives `cloud`
or `region`.

`pinecone` has no field for the deployment type (managed, pod or BYOC). Code
that queries or writes to an index is the same on all three, so the code does
not show it. Only code that creates an index shows it.

Azure AI Search runs only as a Microsoft service, and its address has no
region in it, so `azure_ai_search` has no `provider` and no `region`.

`region` is the cloud region, such as `us-east-1`, when the code writes it in.
Leave it out if the code reads the region from the environment. `any` has no
`provider` and no `region`, because the store is not known.

### protocol

`protocol` says how the code talks to Qdrant: `grpc` or `http`. Qdrant offers
the same API over both. The Python client uses HTTP unless the code sets
`prefer_grpc=True`. The Go, Java and Rust clients use gRPC only. In TypeScript,
`@qdrant/js-client-rest` uses HTTP and `@qdrant/js-client-grpc` uses gRPC.

### modules

`modules` lists the Weaviate modules that the code uses, each one once, such as
`text2vec-openai`, `generative-openai` or `reranker-cohere`. The Weaviate
server must have them turned on. The code shows a module with a helper such as
`Configure.Vectors.text2vec_openai(...)`. A vectorizer module, such as
`text2vec-openai`, makes the vectors on the server, so also write the
capability `integrated_embedding`.

### inferenceEndpoints

`inferenceEndpoints` lists the preconfigured Elasticsearch inference endpoints
that the code names by ID, each one once, such as `.elser-2-elasticsearch` or
`.multilingual-e5-small-elasticsearch`. Their IDs start with a dot. The server
must offer them, and which ones exist depends on the deployment. Write it from
`inference_id` on a `semantic_text` field, or from an `inference_id` in a
query or retriever. Do not write endpoints that the code creates itself with
`inference.put`. Leave it out when the code gives no `inference_id`, because
the default endpoint changes between versions.

### topology

`topology` says how the Redis client reaches the server, when the client class
fixes it: `cluster` (such as `RedisCluster` in redis-py, `NewClusterClient` in
go-redis, `createCluster` in node-redis or `JedisCluster`) or `sentinel` (such
as `Sentinel` in redis-py, `NewFailoverClient` in go-redis, or a
`redis+sentinel://` URL). Leave it out for a client with one address, such as
`redis.Redis`, `NewClient` or `createClient`. A cluster client fails on a
server without cluster mode, so the platform must know.

## Rules

1. The profile comes from the code. A Condition says only what the code fixes.
2. Never fill in a default of the database, the SDK or a wrapper. If the code
   does not write the metric, leave `metric` out. If it does not write the
   size, leave `dimensions` out.
3. Do not add a Condition for a store that runs inside the process, such as
   Chroma `PersistentClient`, Qdrant `":memory:"`, Milvus Lite or embedded
   Weaviate.
4. Code that makes a wrapper for one store, such as `PGVectorStore`,
   `QdrantVectorStore` or `PineconeVectorStore`, uses the type of that store,
   not `any`.
5. `pgvector` capabilities do not include `hybrid_search`: Postgres full-text
   search is part of Postgres itself.
6. Each item with several vectors uses `vectors`, never `vectors` together
   with the top-level `dimensions`, `metric` or `vectorType`.
7. In `pgvector`, the query decides the metric. If one column is searched with
   more than one metric, leave `metric` out.
8. Write `vectorType` whenever the code names the number type, also when that
   is `float32`, such as a `vector(1536)` column.
9. `pinecone` has no deployment type. Write `cloud` and `region` only when the
   code writes them.

## Example: a RAG service on pgvector

A RAG service stores texts in PostgreSQL with pgvector and finds the closest
ones with the `<=>` operator, which is cosine distance. It turns the texts into
vectors with the OpenAI Embeddings API:

```python
from openai import OpenAI
from pgvector import Vector
from pgvector.psycopg import register_vector
import psycopg

conn = psycopg.connect(dbname='pgvector_example', autocommit=True)

conn.execute('CREATE EXTENSION IF NOT EXISTS vector')
register_vector(conn)

conn.execute('CREATE TABLE documents (id bigserial PRIMARY KEY, content text, embedding vector(1536))')


def embed(input):
    client = OpenAI()
    response = client.embeddings.create(input=input, model='text-embedding-3-small')
    return [v.embedding for v in response.data]


query_embedding = embed(['forest'])[0]
result = conn.execute('SELECT content FROM documents ORDER BY embedding <=> %s LIMIT 5', (Vector(query_embedding),)).fetchall()
```

The `vector(1536)` column keeps numbers with single precision, so
`vectorType` is `float32`. The code writes the database name, but not the
host, port, user or password.
psycopg uses libpq, which reads them from `PGHOST`, `PGPORT`, `PGUSER` and
`PGPASSWORD`. libpq has a default for each one, so none is `required`. The
embedding model gets its own Condition from the model extension, so it is not
in this profile. This is the
[resulting profile](examples/rag-service-profile.yaml):

```yaml
apiVersion: runtimeconditions.io/v1alpha1
kind: RuntimeConditionsProfile
metadata:
  name: rag-service
workload:
  uri: https://example.com/rag-service
extensions:
  - https://runtimeconditions.io/extensions/rc/vector-database/0.1.0/runtimeconditions.extension.yaml:0.1.0
conditions:
  - kind: rc.vector_database
    interface:
      type: pgvector
      dimensions: 1536
      metric: cosine
      vectorType: float32
    configuration:
      env:
        - property: host
          name: PGHOST
        - property: port
          name: PGPORT
        - property: user
          name: PGUSER
        - property: password
          name: PGPASSWORD
          sensitive: true
```

## Example: an agent on Qdrant with named vectors and hybrid search

A research agent keeps two named vectors for each note, one for pictures and
one for text, and a sparse vector for keywords. It searches with a hybrid query
that joins a sparse search and a dense search with reciprocal rank fusion
(RRF):

```python
from qdrant_client import QdrantClient, models

client = QdrantClient(url="http://localhost:6333")

client.create_collection(
    collection_name="notes",
    vectors_config={
        "image": models.VectorParams(size=4, distance=models.Distance.DOT),
        "text": models.VectorParams(size=5, distance=models.Distance.COSINE),
    },
    sparse_vectors_config={"text-sparse": models.SparseVectorParams()},
)

client.query_points(
    collection_name="notes",
    prefetch=[
        models.Prefetch(
            query=models.SparseVector(indices=[1, 42], values=[0.22, 0.8]),
            using="text-sparse",
            limit=20,
        ),
        models.Prefetch(
            query=[0.01, 0.45, 0.67, 0.12, 0.33],  # <-- dense vector
            using="text",
            limit=20,
        ),
    ],
    query=models.RrfQuery(rrf=models.Rrf()),
    limit=10,
)
```

Each named vector has its own size and metric, so they go under `vectors`,
without their names. The sparse vector has no size and no metric: it is the
capability `sparse_vectors`. The code does not set `prefer_grpc=True`, so the
Python client talks HTTP. The address is written in the code, so there is no
`configuration`. This is the
[resulting profile](examples/research-agent-profile.yaml):

```yaml
apiVersion: runtimeconditions.io/v1alpha1
kind: RuntimeConditionsProfile
metadata:
  name: research-agent
workload:
  uri: https://example.com/research-agent
extensions:
  - https://runtimeconditions.io/extensions/rc/vector-database/0.1.0/runtimeconditions.extension.yaml:0.1.0
conditions:
  - kind: rc.vector_database
    interface:
      type: qdrant
      protocol: http
      vectors:
        - dimensions: 4
          metric: dot_product
        - dimensions: 5
          metric: cosine
      capabilities: [hybrid_search, sparse_vectors]
```

## Example: a LangChain agent that picks its store at run time

A LangChain retrieval agent reads the setting `retriever_provider` at run time
and makes an Elasticsearch, Pinecone or MongoDB Atlas store from it. The rest
of the agent only sees a LangChain retriever:

```python
@contextmanager
def make_elastic_retriever(configuration, embedding_model):
    connection_options = {}
    if configuration.retriever_provider == "elastic-local":
        connection_options = {
            "es_user": os.environ["ELASTICSEARCH_USER"],
            "es_password": os.environ["ELASTICSEARCH_PASSWORD"],
        }
    else:
        connection_options = {"es_api_key": os.environ["ELASTICSEARCH_API_KEY"]}
    vstore = ElasticsearchStore(
        **connection_options,
        es_url=os.environ["ELASTICSEARCH_URL"],
        index_name="langchain_index",
        embedding=embedding_model,
    )
    yield vstore.as_retriever(search_kwargs=configuration.search_kwargs)


@contextmanager
def make_pinecone_retriever(configuration, embedding_model):
    vstore = PineconeVectorStore.from_existing_index(
        os.environ["PINECONE_INDEX_NAME"], embedding=embedding_model
    )
    yield vstore.as_retriever(search_kwargs=configuration.search_kwargs)


@contextmanager
def make_mongodb_retriever(configuration, embedding_model):
    vstore = MongoDBAtlasVectorSearch.from_connection_string(
        os.environ["MONGODB_URI"],
        namespace="langgraph_retrieval_agent.default",
        embedding=embedding_model,
    )
    yield vstore.as_retriever(search_kwargs=configuration.search_kwargs)


@contextmanager
def make_retriever(config):
    configuration = IndexConfiguration.from_runnable_config(config)
    embedding_model = make_text_encoder(configuration.embedding_model)
    match configuration.retriever_provider:
        case "elastic" | "elastic-local":
            with make_elastic_retriever(configuration, embedding_model) as retriever:
                yield retriever
        case "pinecone":
            with make_pinecone_retriever(configuration, embedding_model) as retriever:
                yield retriever
        case "mongodb":
            with make_mongodb_retriever(configuration, embedding_model) as retriever:
                yield retriever
```

The code does not fix the store, so the type is `any`. The code picks the store
at run time, so `configuration` has one list for each choice under
`alternatives`. The code shows which store each list reaches, so each list
names it with `type`. `retriever_provider` is a LangGraph setting, not an
environment variable, so no list has a `selector`. `PineconeVectorStore.from_existing_index` also reads
`PINECONE_API_KEY` and stops with an error without it. It makes a Pinecone
client with no address, so the Pinecone SDK also reads
`PINECONE_CONTROLLER_HOST`, which is optional. The code shows no size and no
metric. This is the
[resulting profile](examples/retrieval-agent-profile.yaml):

```yaml
apiVersion: runtimeconditions.io/v1alpha1
kind: RuntimeConditionsProfile
metadata:
  name: retrieval-agent
workload:
  uri: https://example.com/retrieval-agent
extensions:
  - https://runtimeconditions.io/extensions/rc/vector-database/0.1.0/runtimeconditions.extension.yaml:0.1.0
conditions:
  - kind: rc.vector_database
    interface:
      type: any
    configuration:
      alternatives:
        - type: elasticsearch
          env:
            - property: url
              name: ELASTICSEARCH_URL
              required: true
            - property: apiKey
              name: ELASTICSEARCH_API_KEY
              sensitive: true
              required: true
        - type: elasticsearch
          env:
            - property: url
              name: ELASTICSEARCH_URL
              required: true
            - property: user
              name: ELASTICSEARCH_USER
              required: true
            - property: password
              name: ELASTICSEARCH_PASSWORD
              sensitive: true
              required: true
        - type: pinecone
          env:
            - property: index
              name: PINECONE_INDEX_NAME
              required: true
            - property: apiKey
              name: PINECONE_API_KEY
              sensitive: true
              required: true
            - property: url
              name: PINECONE_CONTROLLER_HOST
        - type: mongodb
          env:
            - property: url
              name: MONGODB_URI
              sensitive: true
              required: true
```

## Example: a LlamaIndex store on pgvector

A service makes a pgvector store with LlamaIndex and keeps each vector in half
precision:

```python
from llama_index.vector_stores.postgres import PGVectorStore

vector_store = PGVectorStore.from_params(
    database="vector_db",
    host="localhost",
    password="password",
    port=5432,
    user="postgres",
    table_name="essays",
    embed_dim=1536,  # openai embedding dimension
    use_halfvec=True,  # Enable half precision
)
```

`PGVectorStore` is a wrapper for pgvector, so the type is `pgvector`, not
`any`. `use_halfvec=True` keeps the vectors in a `halfvec` column, which is
`vectorType: float16`. The wrapper has no setting for the metric: it always
sorts rows by `cosine_distance`, so `metric` is `cosine`. The address is
written in the code, so there is no `configuration`. This is the
[resulting profile](examples/essay-search-profile.yaml):

```yaml
apiVersion: runtimeconditions.io/v1alpha1
kind: RuntimeConditionsProfile
metadata:
  name: essay-search
workload:
  uri: https://example.com/essay-search
extensions:
  - https://runtimeconditions.io/extensions/rc/vector-database/0.1.0/runtimeconditions.extension.yaml:0.1.0
conditions:
  - kind: rc.vector_database
    interface:
      type: pgvector
      dimensions: 1536
      metric: cosine
      vectorType: float16
```

## Example: a Pinecone index with sparse vectors and full-text search

A service creates a Pinecone index for support articles. The index has a dense
vector field, a sparse vector field, and a text field with full-text search:

```python
from pinecone import Pinecone

pc = Pinecone()
pc.indexes.create(
    name="support-articles",
    schema={
        "fields": {
            "your_vector": {"type": "dense_vector", "dimension": 1024, "metric": "cosine"},
            "keywords": {"type": "sparse_vector"},
            "body": {"type": "string", "full_text_search": {"language": "en", "stemming": True}},
        }
    },
    deployment={"deployment_type": "managed", "cloud": "aws", "region": "us-east-1"},
)
```

`Pinecone()` gets no API key from the code, so the SDK reads `PINECONE_API_KEY`
and stops with an error without it. It also reads the address that it uses to
create and list indexes from `PINECONE_CONTROLLER_HOST`, which is optional.
This is the
[resulting profile](examples/support-articles-profile.yaml):

```yaml
apiVersion: runtimeconditions.io/v1alpha1
kind: RuntimeConditionsProfile
metadata:
  name: support-articles
workload:
  uri: https://example.com/support-articles
extensions:
  - https://runtimeconditions.io/extensions/rc/vector-database/0.1.0/runtimeconditions.extension.yaml:0.1.0
conditions:
  - kind: rc.vector_database
    interface:
      type: pinecone
      dimensions: 1024
      metric: cosine
      cloud: aws
      region: us-east-1
      capabilities: [sparse_vectors, full_text_search]
    configuration:
      env:
        - property: apiKey
          name: PINECONE_API_KEY
          sensitive: true
          required: true
        - property: url
          name: PINECONE_CONTROLLER_HOST
```

## Example: hybrid search on Weaviate Cloud

A quiz service connects to Weaviate Cloud, lets Weaviate turn text into vectors
with its OpenAI module, and searches with a hybrid query:

```python
import os
import weaviate
from weaviate.classes.init import Auth
from weaviate.classes.config import Configure, VectorDistances

client = weaviate.connect_to_weaviate_cloud(
    cluster_url=os.environ["WEAVIATE_URL"],
    auth_credentials=Auth.api_key(os.environ["WEAVIATE_API_KEY"]),
    headers={"X-OpenAI-Api-Key": os.environ["OPENAI_API_KEY"]},
)

client.collections.create(
    "JeopardyQuestion",
    vector_config=Configure.Vectors.text2vec_openai(
        name="default",
        vector_index_config=Configure.VectorIndex.hnsw(
            distance_metric=VectorDistances.COSINE,
        ),
    ),
)

jeopardy = client.collections.use("JeopardyQuestion")
response = jeopardy.query.hybrid(query="food", alpha=0.25, limit=3)
```

`connect_to_weaviate_cloud` reaches only Weaviate Cloud, so `provider` is
`weaviate_cloud`, even though the address comes from the environment.
`text2vec_openai` is the module `text2vec-openai`, and it means that Weaviate
makes the vectors itself, so the capabilities include `integrated_embedding`.
The code does not give the module a size, so `dimensions` is left out. The
Weaviate client reads no environment variables itself: the code reads all
three. Weaviate passes the OpenAI key to its OpenAI module. This is the
[resulting profile](examples/quiz-search-profile.yaml):

```yaml
apiVersion: runtimeconditions.io/v1alpha1
kind: RuntimeConditionsProfile
metadata:
  name: quiz-search
workload:
  uri: https://example.com/quiz-search
extensions:
  - https://runtimeconditions.io/extensions/rc/vector-database/0.1.0/runtimeconditions.extension.yaml:0.1.0
conditions:
  - kind: rc.vector_database
    interface:
      type: weaviate
      metric: cosine
      provider: weaviate_cloud
      modules: [text2vec-openai]
      capabilities: [hybrid_search, integrated_embedding]
    configuration:
      env:
        - property: url
          name: WEAVIATE_URL
          required: true
        - property: apiKey
          name: WEAVIATE_API_KEY
          sensitive: true
          required: true
        - property: openaiApiKey
          name: OPENAI_API_KEY
          sensitive: true
          required: true
```

## Example: a Milvus collection from Rust

A Rust service reads the Milvus address and token from the environment, with a
fallback value for each, and creates a collection with one vector field:

```rust
const DIMENSION: u32 = 4;

let uri = std::env::var("MILVUS_URI").unwrap_or_else(|_| "http://localhost:19530".into());
let token = std::env::var("MILVUS_TOKEN").unwrap_or_else(|_| "root:Milvus".into());
let client = ClientV2::new(&ConnectConfig::new().uri(uri).token(token)).await?;

client
    .create_collection(
        CreateCollectionRequest::builder()
            .collection_name(&collection)
            .schema(
                CollectionSchema::new()
                    .add_field(FieldSchema::new().name("id").data_type(DataType::Int64).primary_key(true))
                    .add_field(
                        FieldSchema::new()
                            .name("embedding")
                            .data_type(DataType::FloatVector)
                            .dimension(DIMENSION),
                    ),
            )
            .index_param(
                IndexParam::new()
                    .field_name("embedding")
                    .index_type(IndexType::AutoIndex)
                    .metric_type(MetricType::Cosine),
            )
            .build()?,
    )
    .await?;
```

`DataType::FloatVector` is `vectorType: float32`. The index type is not part of
this extension. The code has a fallback for both variables, so neither is
`required`. This is the
[resulting profile](examples/milvus-quickstart-profile.yaml):

```yaml
apiVersion: runtimeconditions.io/v1alpha1
kind: RuntimeConditionsProfile
metadata:
  name: milvus-quickstart
workload:
  uri: https://example.com/milvus-quickstart
extensions:
  - https://runtimeconditions.io/extensions/rc/vector-database/0.1.0/runtimeconditions.extension.yaml:0.1.0
conditions:
  - kind: rc.vector_database
    interface:
      type: milvus
      dimensions: 4
      metric: cosine
      vectorType: float32
    configuration:
      env:
        - property: url
          name: MILVUS_URI
        - property: token
          name: MILVUS_TOKEN
          sensitive: true
```

## Example: an OpenSearch k-NN index

A hotel search service reads the OpenSearch address and login from the
environment, with a fallback value for each, and creates an index with a
`knn_vector` field:

```python
host = os.getenv("HOST", default="localhost")
port = int(os.getenv("PORT", 9200))
auth = (os.getenv("USERNAME", "admin"), os.getenv("PASSWORD", "admin"))

client = OpenSearch(
    hosts=[{"host": host, "port": port}],
    http_auth=auth,
    use_ssl=True,
    verify_certs=False,
    ssl_show_warn=False,
)

client.indices.create(
    index="hotels-index",
    body={
        "settings": {"index.knn": True},
        "mappings": {
            "properties": {
                "location": {
                    "type": "knn_vector",
                    "dimension": 2,
                    "method": {"name": "hnsw", "space_type": "l2", "engine": "lucene"},
                },
            }
        },
    },
)
```

`space_type` `"l2"` is `metric: euclidean`. The method name and the engine are
not part of this extension. The OpenSearch Python client reads no address from
the environment: the code reads all four variables itself. This is the
[resulting profile](examples/hotel-search-profile.yaml):

```yaml
apiVersion: runtimeconditions.io/v1alpha1
kind: RuntimeConditionsProfile
metadata:
  name: hotel-search
workload:
  uri: https://example.com/hotel-search
extensions:
  - https://runtimeconditions.io/extensions/rc/vector-database/0.1.0/runtimeconditions.extension.yaml:0.1.0
conditions:
  - kind: rc.vector_database
    interface:
      type: opensearch
      dimensions: 2
      metric: euclidean
    configuration:
      env:
        - property: host
          name: HOST
        - property: port
          name: PORT
        - property: user
          name: USERNAME
        - property: password
          name: PASSWORD
          sensitive: true
```

## Example: a Chroma Cloud collection

A TypeScript service connects to Chroma Cloud and creates a collection that
compares vectors with cosine distance:

```typescript
import { CloudClient } from "chromadb";

const client = new CloudClient();

const collection = await client.createCollection({
  name: "docs",
  configuration: {
    hnsw: {
      space: "cosine",
    },
  },
});
```

`CloudClient` reaches only Chroma Cloud, so `provider` is `chroma_cloud`. It
gets no options from the code, so it reads
the API key from `CHROMA_API_KEY` and stops with an error without it. It also
reads `CHROMA_TENANT` and `CHROMA_DATABASE`, which are optional. This is the
[resulting profile](examples/docs-search-profile.yaml):

```yaml
apiVersion: runtimeconditions.io/v1alpha1
kind: RuntimeConditionsProfile
metadata:
  name: docs-search
workload:
  uri: https://example.com/docs-search
extensions:
  - https://runtimeconditions.io/extensions/rc/vector-database/0.1.0/runtimeconditions.extension.yaml:0.1.0
conditions:
  - kind: rc.vector_database
    interface:
      type: chroma
      metric: cosine
      provider: chroma_cloud
    configuration:
      env:
        - property: apiKey
          name: CHROMA_API_KEY
          sensitive: true
          required: true
        - property: tenant
          name: CHROMA_TENANT
        - property: database
          name: CHROMA_DATABASE
```

## Example: semantic and keyword search on Elasticsearch

A Python service connects to Elasticsearch with an address and an API key from
the environment, creates an index whose `description` field has the type
`semantic_text`, and searches with a keyword query and a semantic query
together:

```python
import os
from elasticsearch import Elasticsearch

es = Elasticsearch(
    os.environ["ES_URL"],
    api_key=os.environ["ES_API_KEY"],
)

es.indices.create(
    index="books",
    mappings={
        "properties": {
            "description": {
                "type": "semantic_text",
            }
        }
    },
)

resp = es.search(
    index="books",
    query={
        "bool": {
            "should": [
                {
                    "match": {
                        "title": "wind"
                    }
                },
                {
                    "semantic": {
                        "field": "description",
                        "query": "young magician coming of age",
                    }
                },
            ]
        }
    },
)
```

`semantic_text` makes Elasticsearch turn the text into vectors itself, so the
capabilities include `integrated_embedding`. The `bool` query joins a keyword
`match` query and a `semantic` query, which is `hybrid_search`. The code names
no `inference_id`, so `inferenceEndpoints` is left out. The address comes only
from the environment, so there is no `provider`. This is the
[resulting profile](examples/book-search-profile.yaml):

```yaml
apiVersion: runtimeconditions.io/v1alpha1
kind: RuntimeConditionsProfile
metadata:
  name: book-search
workload:
  uri: https://example.com/book-search
extensions:
  - https://runtimeconditions.io/extensions/rc/vector-database/0.1.0/runtimeconditions.extension.yaml:0.1.0
conditions:
  - kind: rc.vector_database
    interface:
      type: elasticsearch
      capabilities: [integrated_embedding, hybrid_search]
    configuration:
      env:
        - property: url
          name: ES_URL
          required: true
        - property: apiKey
          name: ES_API_KEY
          sensitive: true
          required: true
```

## Example: three kinds of vectors in MongoDB

A Node.js service creates a MongoDB Vector Search index with three vector
fields, and packs the vectors of each field as BinData vectors of a different
number type:

```javascript
import { MongoClient, BSON } from "mongodb";
const { Binary } = BSON;

const uri = process.env.MONGODB_URI || "<CONNECTION-STRING>";
const client = new MongoClient(uri);
const db = client.db("<DATABASE-NAME>");
const collection = db.collection("<COLLECTION-NAME>");

const index = {
  name: "<INDEX-NAME>",
  type: "vectorSearch",
  definition: {
    fields: [
      {
        type: "vector",
        numDimensions: 1024,
        path: "bsonEmbeddings.float32",
        similarity: "dotProduct",
      },
      {
        type: "vector",
        numDimensions: 1024,
        path: "bsonEmbeddings.int8",
        similarity: "dotProduct",
      },
      {
        type: "vector",
        numDimensions: 1024,
        path: "bsonEmbeddings.int1",
        similarity: "euclidean",
      },
    ],
  },
};
const result = await collection.createSearchIndex(index);

const bsonFloat32 = Binary.fromFloat32Array(new Float32Array(embeddings.float));
const bsonInt8 = Binary.fromInt8Array(new Int8Array(embeddings.int8));
const bsonPackedBits = Binary.fromPackedBits(new Uint8Array(embeddings.ubinary));
```

Each vector has its own number type, so they go under `vectors`.
`Binary.fromPackedBits` packs one bit for each number, which is `binary`. The
MongoDB drivers read no address from the environment, but this code reads
`MONGODB_URI` itself. Its fallback is the placeholder `"<CONNECTION-STRING>"`,
which the driver rejects in the `MongoClient` constructor, so the variable is
`required`. This is the
[resulting profile](examples/bson-vectors-profile.yaml):

```yaml
apiVersion: runtimeconditions.io/v1alpha1
kind: RuntimeConditionsProfile
metadata:
  name: bson-vectors
workload:
  uri: https://example.com/bson-vectors
extensions:
  - https://runtimeconditions.io/extensions/rc/vector-database/0.1.0/runtimeconditions.extension.yaml:0.1.0
conditions:
  - kind: rc.vector_database
    interface:
      type: mongodb
      vectors:
        - dimensions: 1024
          metric: dot_product
          vectorType: float32
        - dimensions: 1024
          metric: dot_product
          vectorType: int8
        - dimensions: 1024
          metric: euclidean
          vectorType: binary
    configuration:
      env:
        - property: url
          name: MONGODB_URI
          sensitive: true
          required: true
```

## Example: a Redis index on JSON documents

A Python service connects to Redis with redis-py and creates an index that
reads JSON documents and has a vector field:

```python
import redis
from redis.commands.search.field import TextField, TagField, VectorField
from redis.commands.search.index_definition import IndexDefinition, IndexType

r = redis.Redis(decode_responses=True)

schema = (
    TextField("$.content", as_name="content"),
    TagField("$.genre", as_name="genre"),
    VectorField(
        "$.embedding", "HNSW", {
            "TYPE": "FLOAT32",
            "DIM": 384,
            "DISTANCE_METRIC": "L2"
        },
        as_name="embedding"
    )
)

r.ft("vector_json_idx").create_index(
    schema,
    definition=IndexDefinition(
        prefix=["jdoc:"], index_type=IndexType.JSON
    )
)
```

`L2` is `euclidean`. `IndexType.JSON` makes the index read JSON documents, so
the server needs the JSON data type, which is the capability `json_storage`. A
`TEXT` field alone is not `full_text_search`. `redis.Redis` is a client with
one address, so there is no `topology`. redis-py reads no environment
variables, so there is no `configuration`. This is the
[resulting profile](examples/json-docs-search-profile.yaml):

```yaml
apiVersion: runtimeconditions.io/v1alpha1
kind: RuntimeConditionsProfile
metadata:
  name: json-docs-search
workload:
  uri: https://example.com/json-docs-search
extensions:
  - https://runtimeconditions.io/extensions/rc/vector-database/0.1.0/runtimeconditions.extension.yaml:0.1.0
conditions:
  - kind: rc.vector_database
    interface:
      type: redis
      dimensions: 384
      metric: euclidean
      vectorType: float32
      capabilities: [json_storage]
```

## Example: hybrid search on Azure AI Search

A Python service reads the address and the key of an Azure AI Search service
from the environment, creates an index with a vector field, and searches with a
text and a vector together:

```python
service_endpoint = os.environ["AZURE_SEARCH_SERVICE_ENDPOINT"]
key = os.environ["AZURE_SEARCH_API_KEY"]

fields = [
    SearchField(
        name="DescriptionVector",
        type=SearchFieldDataType.Collection(SearchFieldDataType.SINGLE),
        searchable=True,
        vector_search_dimensions=1536,
        vector_search_profile_name="hotels-sample-vector-profile",
    ),
]

vector_search = VectorSearch(
    algorithms=[
        HnswAlgorithmConfiguration(name="hotels-sample-hnsw-config"),
        ExhaustiveKnnAlgorithmConfiguration(name="hotels-sample-eknn-config"),
    ],
    profiles=[
        VectorSearchProfile(
            name="hotels-sample-vector-profile",
            algorithm_configuration_name="hotels-sample-hnsw-config",
        )
    ],
)

search_client = SearchClient(service_endpoint, index_name, AzureKeyCredential(key))

vector_query = VectorizedQuery(
    vector=vector,
    k_nearest_neighbors=5,
    fields="DescriptionVector",
)

results = search_client.search(
    search_text="historic hotel walk to restaurants and shopping",
    vector_queries=[vector_query],
    select=["HotelId", "HotelName", "Description", "Category", "Tags"],
    top=5,
)
```

`Collection(SearchFieldDataType.SINGLE)` keeps numbers with single precision,
so `vectorType` is `float32`. The HNSW algorithm sets no metric, so `metric` is
left out. A query with `search_text` and `vector_queries` together is
`hybrid_search`. The Azure search SDKs read no environment variables, but the
code reads both variables itself and fails without them. This is the
[resulting profile](examples/hotel-hybrid-search-profile.yaml):

```yaml
apiVersion: runtimeconditions.io/v1alpha1
kind: RuntimeConditionsProfile
metadata:
  name: hotel-hybrid-search
workload:
  uri: https://example.com/hotel-hybrid-search
extensions:
  - https://runtimeconditions.io/extensions/rc/vector-database/0.1.0/runtimeconditions.extension.yaml:0.1.0
conditions:
  - kind: rc.vector_database
    interface:
      type: azure_ai_search
      dimensions: 1536
      vectorType: float32
      capabilities: [hybrid_search]
    configuration:
      env:
        - property: url
          name: AZURE_SEARCH_SERVICE_ENDPOINT
          required: true
        - property: apiKey
          name: AZURE_SEARCH_API_KEY
          sensitive: true
          required: true
```

## Configuration

`configuration` is optional. It says which environment variables your code, or
the database SDK it uses, reads to reach the database. It lists only the names
of the variables, never their values. The platform finds the values and puts
them in those variables.

Use `env` for one list. Use `alternatives` for two or more lists, each of which
works on its own. The order of the lists means nothing: your code decides what
happens when more than one list is set. On the types that have `provider`, an
item under `alternatives` can say which service its list reaches with
`provider`. If the interface already names `provider`, the items under
`alternatives` do not.

On the type `any`, an item under `alternatives` can say which store its list
reaches with `type`, such as `type: pinecone`. Write it when the code shows
the store. When every list has a `type`, the platform picks one list whose
type it offers and fills only that list. The top-level fields, such as
`dimensions`, `metric` and `capabilities`, still apply to the store that is
picked. Only `any` takes `type` on its lists.

When an environment variable picks the store, such as a `VECTOR_STORE`
variable that the code reads and switches on, put it in each list with the
property `selector`. A store that runs inside the process, such as an
in-memory store, gets no list.

Each entry has:

- `property`: which setting the variable holds, in camelCase, such as `apiKey`.
- `name`: the name of the environment variable, such as `PGPASSWORD`.
- `sensitive` (optional): `true` if the value is secret.
- `required` (optional): `true` if the list does not work without the variable.
  Leave it out if the code or the SDK can do without it, for example because it
  has a default value. A fallback that cannot work, such as a placeholder or an
  empty string, does not make the variable optional.

`property` is open. These values are known: `url`, `host`, `port`, `apiKey`,
`user`, `password`, `database`, `tenant`, `index`, `collection`, `namespace`,
`region`, `cloudId` (an Elastic Cloud ID) and `selector` (a variable that
picks which store or service the code uses). On `azure_ai_search`, an address
or key that the code puts into a vectorizer, which the search service then
calls, gets `vectorizerUrl` or `vectorizerApiKey`.

### What to list

1. List a variable if your code reads it, or if the database SDK or driver
   reads it itself in the way your code uses it.
2. A value that the code passes, such as `api_key=...` or `host="localhost"`,
   replaces the variable that the SDK would read for that setting. Do not list
   that variable. A value on a data model counts too, such as a Semantic Kernel
   `collection_name`, which replaces `AZURE_AI_SEARCH_INDEX_NAME`.
3. If one required setting can come from several sets of names, give each set
   its own list under `alternatives`.
4. Do not list variables that only the AWS, Google Cloud or Azure core SDKs
   read through their own credential and region chain, such as the AWS
   credentials used to sign OpenSearch requests.
5. Do not list variables for logging, debugging, timeouts or tests.
6. `DATABASE_URL` is not read by any Postgres driver. List it only when your
   code reads it, and mark it `sensitive` when it holds a password.

### Variables that the SDKs read

| Client | Variables (property) |
| --- | --- |
| Postgres through libpq (psycopg), asyncpg, node-postgres, Postgres.js, pgx, lib/pq, sqlx | `PGHOST` (host), `PGPORT` (port), `PGDATABASE` (database), `PGUSER` (user), `PGPASSWORD` (password), each only when the code does not give that setting |
| Postgres through pgjdbc, rust-postgres, pg8000 | none |
| Qdrant clients | none |
| `Pinecone()` (Python), Go `NewClient`, Rust client | `PINECONE_API_KEY` (apiKey), `PINECONE_CONTROLLER_HOST` (url) |
| `new Pinecone()` (TypeScript), with no options | `PINECONE_API_KEY` (apiKey), `PINECONE_CONTROLLER_HOST` (url) |
| Pinecone Java client | none |
| Weaviate clients | none |
| `connections.connect()` (pymilvus) | `MILVUS_URI` (url) |
| `MilvusClient` (pymilvus) and the other Milvus SDKs | none |
| opensearch-go, when `Addresses` is empty | `OPENSEARCH_URL` (url) |
| the other OpenSearch clients | none for the address or the login |
| `chromadb.CloudClient()` (Python), `new CloudClient()` (TypeScript) | `CHROMA_API_KEY` (apiKey, required), `CHROMA_TENANT` (tenant), `CHROMA_DATABASE` (database) |
| `ChromaHttpClient::cloud()` (Rust) | `CHROMA_API_KEY` (apiKey, required), `CHROMA_ENDPOINT` (url) or `CHROMA_HOST` (host), `CHROMA_TENANT` (tenant), `CHROMA_DATABASE` (database) |
| go-elasticsearch, with no address and no Cloud ID | `ELASTICSEARCH_URL` (url) |
| the other Elasticsearch clients | none |
| MongoDB drivers | none |
| LlamaIndex `MongoDBAtlasVectorSearch` with no client | `MONGODB_URI` (url, required) |
| Semantic Kernel `MongoDBAtlasCollection` or `MongoDBAtlasStore` with no client | `MONGODB_ATLAS_CONNECTION_STRING` (url, required), `MONGODB_ATLAS_DATABASE_NAME` (database), `MONGODB_ATLAS_INDEX_NAME` (index) |
| Redis clients | none |
| redisvl, with no `redis_url` and no client | `REDIS_URL` (url, required) |
| Semantic Kernel Redis collections, with no client and no connection string | `REDIS_CONNECTION_STRING` (url, required) |
| Azure AI Search SDKs | none |
| Semantic Kernel `AzureAISearchCollection` or `AzureAISearchStore` | `AZURE_AI_SEARCH_ENDPOINT` (url, required), `AZURE_AI_SEARCH_API_KEY` (apiKey, required when the code gives no Azure credential), `AZURE_AI_SEARCH_INDEX_NAME` (index, read only when neither the code nor the data model gives a collection name) |

Some wrappers read variables of their own, such as `PINECONE_API_KEY` and
`PINECONE_INDEX_NAME` in `PineconeVectorStore` (langchain-pinecone), or
`QDRANT_URL` and `QDRANT_API_KEY` in `QdrantVectorStore` (`@langchain/qdrant`).
List them when the code uses the wrapper in the way that reads them.

## What this extension does not say

It does not hold the values of addresses, API keys or other credentials. It
does not say which index algorithm the database uses (such as HNSW or IVF), how
the index compresses vectors (quantization), how many shards or replicas it has, or the names of collections, indexes, tables or
vectors. It does not say how data gets into the database. A size, metric,
provider or region appears only when the code fixes it.

## Sources

Every example above comes from SDK code or documents in these places. Some
examples put two snippets from the same source together, such as the Qdrant
and Weaviate examples, which join a snippet that creates a collection with a
snippet that searches. To make the snippets fit together, they use one
collection name and the same vector names, and the Qdrant dense query vector
has the size of its vector. The LlamaIndex example uses a plain table name.
The MongoDB example joins the snippet that creates the index with the snippet
that packs the vectors. The MongoDB and Azure AI Search examples leave out
lines that do not change the profile, such as printing and loading files.
Every value that the profile uses, such as a size,
a metric or an environment variable, is the value in the source.

- pgvector operators, types and index classes:
  [pgvector README](https://github.com/pgvector/pgvector/blob/master/README.md)
- the RAG service:
  [pgvector-python examples/openai/example.py](https://github.com/pgvector/pgvector-python/blob/master/examples/openai/example.py);
  libpq variables:
  [PostgreSQL libpq environment variables](https://www.postgresql.org/docs/current/libpq-envars.html)
- Postgres drivers that read `PG*` variables:
  [asyncpg connect_utils.py](https://github.com/MagicStack/asyncpg/blob/master/asyncpg/connect_utils.py),
  [node-postgres connection-parameters.js](https://github.com/brianc/node-postgres/blob/master/packages/pg/lib/connection-parameters.js),
  [Postgres.js src/index.js](https://github.com/porsager/postgres/blob/master/src/index.js),
  [pgx pgconn/config.go](https://github.com/jackc/pgx/blob/master/pgconn/config.go),
  [lib/pq connector.go](https://github.com/lib/pq/blob/main/connector.go),
  [sqlx-postgres options/mod.rs](https://github.com/launchbadge/sqlx/blob/main/sqlx-postgres/src/options/mod.rs)
- the Qdrant agent:
  [qdrant-client QdrantClient](https://github.com/qdrant/qdrant-client/blob/master/qdrant_client/qdrant_client.py),
  [named vectors](https://github.com/qdrant/landing_page/blob/master/qdrant-landing/content/documentation/headless/snippets/create-collection/named-vectors/python.py#L1-L12),
  [hybrid query with RRF](https://github.com/qdrant/landing_page/blob/master/qdrant-landing/content/documentation/headless/snippets/query-points/hybrid-rrf-sparse/_server/python.py#L1-L21)
- the LangChain agent:
  [retrieval-agent-template retrieval.py](https://github.com/langchain-ai/retrieval-agent-template/blob/bf0b20c0bcb74044303e90522a7162f67a3a0a0b/src/retrieval_graph/retrieval.py),
  [langchain-pinecone vectorstores.py](https://github.com/langchain-ai/langchain-pinecone/blob/2563646cde12a0d4593de9b21a28ff2c1eab9f7b/libs/pinecone/langchain_pinecone/vectorstores.py)
- the LlamaIndex store:
  [llama-index-vector-stores-postgres base.py](https://github.com/run-llama/llama_index/blob/500475545686335e9eaae639caea78f4cab5c1d2/llama-index-integrations/vector_stores/llama-index-vector-stores-postgres/llama_index/vector_stores/postgres/base.py)
- Pinecone:
  [python-sdk docs/guides/concepts.md](https://github.com/pinecone-io/python-sdk/blob/main/docs/guides/concepts.md),
  [python-sdk _internal/config.py](https://github.com/pinecone-io/python-sdk/blob/main/pinecone/_internal/config.py),
  [pinecone-ts-client src/pinecone.ts](https://github.com/pinecone-io/pinecone-ts-client/blob/main/src/pinecone.ts),
  [go-pinecone pinecone/client.go](https://github.com/pinecone-io/go-pinecone/blob/main/pinecone/client.go),
  [pinecone-rust-client src/pinecone/mod.rs](https://github.com/pinecone-io/pinecone-rust-client/blob/main/src/pinecone/mod.rs)
- Weaviate:
  [hybrid search](https://github.com/weaviate/docs/blob/main/_includes/code/howto/search.hybrid.py#L7-L22) and [its alpha query](https://github.com/weaviate/docs/blob/main/_includes/code/howto/search.hybrid.py#L156-L168),
  [collection with a vectorizer and a distance metric](https://github.com/weaviate/docs/blob/main/_includes/code/howto/manage-data.collections.py#L189-L211),
  [text2vec_openai](https://github.com/weaviate/weaviate-python-client/blob/main/weaviate/collections/classes/config_vectors.py)
- Milvus:
  [milvus-sdk-rust quickstart](https://github.com/milvus-io/milvus-sdk-rust/blob/main/tutorial/1_quickstart/src/main.rs),
  [pymilvus settings.py](https://github.com/milvus-io/pymilvus/blob/master/pymilvus/settings.py),
  [Milvus Lite](https://milvus.io/docs/milvus_lite.md)
- OpenSearch:
  [opensearch-py samples/knn/knn_efficient_filter.py](https://github.com/opensearch-project/opensearch-py/blob/main/samples/knn/knn_efficient_filter.py),
  [opensearch-py guides/auth.md](https://github.com/opensearch-project/opensearch-py/blob/main/guides/auth.md),
  [opensearch-go internal/envvars/envvars.go](https://github.com/opensearch-project/opensearch-go/blob/main/internal/envvars/envvars.go)
- Chroma:
  [chroma-client cloud-client.ts](https://github.com/chroma-core/chroma/blob/main/clients/new-js/packages/chromadb/src/cloud-client.ts),
  [chromadb/\_\_init\_\_.py](https://github.com/chroma-core/chroma/blob/main/chromadb/__init__.py),
  [collection configuration](https://github.com/chroma-core/chroma/blob/main/docs/mintlify/docs/collections/configure.mdx),
  [Rust client options.rs](https://github.com/chroma-core/chroma/blob/main/rust/chroma/src/client/options.rs)
- Elasticsearch:
  [vector and full-text search guide](https://github.com/elastic/docs-content/blob/c63c41a1e25e033f23d95caa7e432f6d47b05660/solutions/vector-database/vector-full-text-search.md#L165-L172) with
  [its mapping](https://github.com/elastic/docs-content/blob/c63c41a1e25e033f23d95caa7e432f6d47b05660/solutions/vector-database/vector-full-text-search.md#L317-L329) and
  [its query](https://github.com/elastic/docs-content/blob/c63c41a1e25e033f23d95caa7e432f6d47b05660/solutions/vector-database/vector-full-text-search.md#L1240-L1260),
  [go-elasticsearch elasticsearch.go](https://github.com/elastic/go-elasticsearch/blob/f13cda04963bfeb467279a4f1151dbe71d76a90d/elasticsearch.go#L693-L705)
- MongoDB:
  [create-index.js](https://github.com/mongodb/docs/blob/9b791aa9ba2ecd07155bef237f8a9af39432c3b9/content/vector-search/source/includes/bson-bindata-vectors/code-snippets/nodejs/create-index.js#L1-L45),
  [convert-embeddings.js](https://github.com/mongodb/docs/blob/9b791aa9ba2ecd07155bef237f8a9af39432c3b9/content/vector-search/source/includes/bson-bindata-vectors/code-snippets/nodejs/convert-embeddings.js#L28-L31),
  [Semantic Kernel mongodb.py](https://github.com/microsoft/semantic-kernel/blob/b01e723e1e8f314ffe84256d36cefd4d209c3242/python/semantic_kernel/connectors/mongodb.py#L67-L84)
- Redis:
  [redis-py home_query_vec.py](https://github.com/redis/docs/blob/a03ad1b4e5e5828edad4a7c836d652fc15dd630d/local_examples/client-specific/redis-py/home_query_vec.py#L112-L129),
  [vector field options](https://github.com/redis/docs/blob/a03ad1b4e5e5828edad4a7c836d652fc15dd630d/content/develop/ai/search-and-query/vectors/_index.md#L77-L79),
  [redisvl connection.py](https://github.com/redis/redis-vl-python/blob/d0745eeb1c1cd26e35ef512132773978ce75315d/redisvl/redis/connection.py#L270-L275),
  [Semantic Kernel redis.py](https://github.com/microsoft/semantic-kernel/blob/b01e723e1e8f314ffe84256d36cefd4d209c3242/python/semantic_kernel/connectors/redis.py#L198-L208)
- Azure AI Search:
  [azure-search-documents sample_query_vector.py](https://github.com/Azure/azure-sdk-for-python/blob/2a4456802355a91700a6f00afdac61ccd204cc76/sdk/search/azure-search-documents/samples/sample_query_vector.py#L50-L132) and
  [its hybrid search](https://github.com/Azure/azure-sdk-for-python/blob/2a4456802355a91700a6f00afdac61ccd204cc76/sdk/search/azure-search-documents/samples/sample_query_vector.py#L233-L247),
  [Semantic Kernel azure_ai_search.py](https://github.com/microsoft/semantic-kernel/blob/b01e723e1e8f314ffe84256d36cefd4d209c3242/python/semantic_kernel/connectors/azure_ai_search.py#L135-L186)
