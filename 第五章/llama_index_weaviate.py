"""5.2.3 定制化。书上把默认内存库换成 Weaviate，模型和嵌入换成 GPT-4 与 OpenAIEmbedding。

书上的连接是 weaviate.Client(url="http://localhost:8080")。现在的客户端用 connect_to_local，
并且还要打开 gRPC 端口 50051。类名是 StorageContext，不是书上印的 storageContext。
不设 Settings 时仍会去调 OpenAI。嵌入用本机 BAAI/bge-m3，回答用 deepseek-flash。
密钥是 DEEPSEEK_API_CODE_KEY，不写进 .env。

先启动 Weaviate：
  docker run -d --name weaviate -p 8080:8080 -p 50051:50051 \
    -v weaviate_data:/var/lib/weaviate \
    -e PERSISTENCE_DATA_PATH=/var/lib/weaviate \
    -e CLUSTER_HOSTNAME=node1 \
    -e AUTHENTICATION_ANONYMOUS_ACCESS_ENABLED=true \
    cr.weaviate.io/semitechnologies/weaviate:1.41.3

运行：
  conda activate ai_code
  python -m pip install weaviate-client llama-index-vector-stores-weaviate
  python 第五章/llama_index_weaviate.py
"""
import logging
import os
from pathlib import Path

import tiktoken
import weaviate
from llama_index.core import Settings, SimpleDirectoryReader, StorageContext, VectorStoreIndex
from llama_index.core.base.llms.types import LLMMetadata
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from llama_index.llms.openai import OpenAI
from llama_index.vector_stores.weaviate import WeaviateVectorStore


class DeepSeek(OpenAI):
    """OpenAI 兼容客户端。这个类的元数据只认 OpenAI 模型名，deepseek-flash 不在名单里。"""

    @property
    def metadata(self) -> LLMMetadata:
        return LLMMetadata(
            context_window=8192,
            num_output=self.max_tokens or -1,
            is_chat_model=True,
            is_function_calling_model=False,
            model_name=self.model,
        )

    @property
    def _tokenizer(self):
        return tiktoken.get_encoding("cl100k_base")


logging.getLogger("pypdf").setLevel(logging.ERROR)

# 只读这一本。书上是 SimpleDirectoryReader("files")。
PDF_PATH = Path(__file__).resolve().parent.parent / "第三章" / "pdf" / "ExplorersGuide.pdf"
QUESTION = "What color is Link's outfit?"

# 书上是 Settings.llm = OpenAI(model="gpt-4") 和 OpenAIEmbedding()。
Settings.chunk_size = 512
Settings.chunk_overlap = 50
Settings.embed_model = HuggingFaceEmbedding(
    model_name="BAAI/bge-m3",
    cache_folder=str(Path.home() / ".cache" / "huggingface" / "hub"),
    local_files_only=True,
    device="cpu",
    max_length=512,
    embed_batch_size=16,
)
Settings.llm = DeepSeek(
    model="deepseek-flash",
    api_key=os.environ["DEEPSEEK_API_CODE_KEY"],
    api_base="https://api.deepseek.com",
    additional_kwargs={"extra_body": {"thinking": {"type": "disabled"}}},
)

# 连接本机 Weaviate，并创建向量存储。集合名和 text_key 跟书上一样。
client = weaviate.connect_to_local()
vector_store = WeaviateVectorStore(
    weaviate_client=client, index_name="BlogPost", text_key="content"
)
# Weaviate 会留下上次写入的段落。重跑前先删掉同名集合，避免重复。
vector_store.delete_index()

# 为嵌入构建存储。书上印成了 storageContext。
storage_context = StorageContext.from_defaults(vector_store=vector_store)

# 加载文档并创建索引
documents = SimpleDirectoryReader(input_files=[str(PDF_PATH)]).load_data()
print(f"读入 {len(documents)} 页：{PDF_PATH.name}", flush=True)
index = VectorStoreIndex.from_documents(documents, storage_context=storage_context)

# 查询数据。索引建好之后，问法和默认示例一样。
query_engine = index.as_query_engine()
response = query_engine.query(QUESTION)
print(response)
client.close()
