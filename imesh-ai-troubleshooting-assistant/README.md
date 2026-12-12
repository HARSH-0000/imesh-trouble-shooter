# Kubernetes Troubleshooting Assistant (Langflow + RAG)

An AI support assistant that answers Kubernetes fundamentals and first-level troubleshooting questions using a small, curated knowledge base. The project demonstrates a Retrieval-Augmented Generation (RAG) workflow in Langflow: user query → semantic retrieval → grounded prompt → LLM response.

> **Scope:** This is an educational support assistant, not an automated production remediation system. It does not execute cluster commands or make changes to Kubernetes resources.

## 1. What was built

The assistant focuses on Kubernetes Basics: Pods, Deployments, Services, Namespaces, and common `kubectl` troubleshooting checks. It retrieves relevant passages from three local knowledge documents before asking the LLM to generate an answer. The prompt instructs the model to be concise, explain commands safely, distinguish evidence from assumptions, and admit when the knowledge base does not contain the answer.

## 2. Architecture

```text
                         OFFLINE / ONE-TIME INGESTION
knowledge/*.txt → Read File → Text Splitter → Embeddings → Chroma Vector Store
                                                        │
                                                        ▼
USER QUESTION → Chat Input → Query Embedding → Chroma Retriever
                                              │
                                              ▼
                                  Retrieved context + question
                                              │
                                              ▼
                                       Prompt Template
                                              │
                                              ▼
                                        Groq Chat Model
                                              │
                                              ▼
                                         Chat Output
```

The knowledge ingestion step populates the vector store. At question time, the query is embedded, the most similar chunks are retrieved, and only those chunks are supplied as grounding context to the LLM.

## 3. Technology

| Layer | Choice |
|---|---|
| Workflow orchestration | Langflow |
| LLM | Groq (`openai/gpt-oss-120b`) |
| Embeddings | HuggingFace `sentence-transformers/all-MiniLM-L6-v2` |
| Vector database | Chroma |
| Knowledge format | Three plain-text files |
| Runtime | Python 3.11+ |

Model availability and component labels can vary by Langflow version. If the exact model is not listed, select a currently available Groq chat model and update the README accordingly.

## 4. Repository structure

```text
.
├── README.md
├── .env.example
├── .gitignore
├── docker-compose.yml
├── requirements.txt
├── langflow/
│   ├── workflow.json
│   └── PROMPT.md
├── knowledge/
│   ├── 01-kubernetes-workloads.txt
│   ├── 02-kubernetes-networking.txt
│   └── 03-kubernetes-troubleshooting.txt
└── docs/
    └── TEST_CASES.md
```

## 5. How to run

### Option A: Docker (recommended)

1. Install Docker Desktop / Docker Engine.
2. Copy `.env.example` to `.env` and add your Groq API key.
3. Start Langflow:

   ```bash
   docker compose up -d
   ```

4. Open `http://localhost:7860` and create your Langflow account.
5. Import `langflow/workflow.json` from the Langflow workspace using **Import**.
6. Configure the Groq component with your API key (prefer a Langflow secret/environment variable; do not commit credentials).
7. Build/populate the Chroma collection using the three files in `knowledge/` (see the RAG setup below), then connect the retriever to the prompt's `context` input.
8. Open the Playground, ask one of the example questions, and inspect the retriever output to confirm that relevant source chunks were returned.

### Option B: Run Langflow with pip

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
langflow run
```

Then open `http://localhost:7860`.

### RAG component configuration (Langflow 1.14)

Langflow 1.14 retired the standalone Chroma vector-store and provider-specific Groq components (importing a pre-1.14 scaffold fails in Playground with `Error while creating graph from payload: '_type'`). The included `workflow.json` therefore uses 1.14-native components: **Chat Input → Chroma Retriever (custom component) → Prompt Template → Language Model (Groq, `openai/gpt-oss-120b`) → Chat Output**.

**Knowledge ingestion (run when documents change):**

Documents are indexed into the local Chroma collection `kubernetes-support` (persisted in `./chroma_db`) by `scripts/ingest.py`, which chunks at 700/100 and embeds with `sentence-transformers/all-MiniLM-L6-v2`. It resets the collection before writing, so re-runs do not duplicate chunks:

```bash
docker cp scripts/ingest.py imesh-kubernetes-support:/app/ingest.py
docker exec imesh-kubernetes-support python3 /app/ingest.py
```

**Question answering (as wired in `workflow.json`):**

1. **Chat Input** feeds both the retriever query and the Prompt's `question` variable.
2. The **Chroma Retriever** custom component reads the same `kubernetes-support` collection from `./chroma_db` (`/app/chroma_db` in Docker) with the same embedding model, top-k `3`. These parameters must match ingestion.
3. Retrieved chunks are passed to the **Prompt Template** as `context`, together with the question.
4. The prompt goes to the unified **Language Model** node configured for provider `Groq` with model-name override `openai/gpt-oss-120b`; its API key resolves the `GROQ_API_KEY` variable from `.env` (passed into the container by Docker Compose). `max_tokens` is set to 2048 because `gpt-oss-120b` is a reasoning model.
5. The Language Model's `text_output` goes to **Chat Output**.

Persistence note: `docker-compose.yml` sets `LANGFLOW_DATABASE_URL=sqlite:////app/data/langflow.db` and mounts the `langflow_data` volume at `/app/data`, so flows and settings survive container recreation (Langflow 1.14 otherwise defaults its database into the installed package directory, which is lost on recreate).

## 6. Prompt design

See [`langflow/PROMPT.md`](langflow/PROMPT.md). Core rules:

- Use retrieved context as the primary source of truth.
- Do not invent commands, flags, resource names, or cluster state.
- If the context is insufficient, say so and ask for the missing diagnostic output.
- Explain potentially disruptive commands and prefer read-only diagnostics first.
- Keep answers structured: likely cause, checks, next action, and a simple analogy when useful.

## 7. Example questions tested / test plan

Use these questions in the Langflow Playground. Record your actual outputs and add screenshots before submission.

| # | Question | Expected retrieval / answer focus |
|---|---|---|
| 1 | What is a Kubernetes Pod, and why can it contain more than one container? | Pod definition, shared network namespace and storage volumes |
| 2 | What is the difference between a Deployment and a Pod? | Deployment desired state/replicas/rollouts versus Pod runtime unit |
| 3 | A Pod is stuck in `Pending`. What should I check first? | `kubectl describe pod`, events, scheduling constraints, resource requests |
| 4 | Why can a Service not reach my application Pods? | selectors, labels, endpoints, targetPort/containerPort, readiness |
| 5 | What is a Namespace and when should I use one? | logical isolation and resource organization; not a hard security boundary |

Example read-only diagnostic commands that the assistant may recommend when relevant:

```bash
kubectl get pods -n <namespace> -o wide
kubectl describe pod <pod-name> -n <namespace>
kubectl get events -n <namespace> --sort-by=.metadata.creationTimestamp
kubectl get svc,endpoints -n <namespace>
kubectl get deploy,rs,pods -n <namespace>
```

**Evidence checklist:** capture (1) the complete Langflow canvas, (2) a successful answer for question 1, (3) a troubleshooting answer for question 3, and (4) the Chroma/retriever output showing source chunks. Put the screenshots in `docs/screenshots/` and link them here. Do not claim tests passed until you have run them against your configured model and vector store.

## 8. What I learned

- A RAG workflow has two distinct phases: indexing documents and retrieving relevant chunks at query time.
- Embeddings map text into vectors so semantically related questions can retrieve relevant passages even when they do not share exact keywords.
- The prompt is important for controlling grounding, uncertainty, and operational safety, but it cannot compensate for poor retrieval.
- I would improve this prototype by adding source citations, a Kubernetes version-aware documentation corpus, evaluation cases for retrieval quality, and an optional read-only Kubernetes diagnostics tool with explicit permission boundaries.

## 9. Security and operational notes

- Never commit `.env`, API keys, kubeconfigs, or cluster credentials.
- This assistant only explains diagnostics; it does not connect to or modify a live cluster.
- Review commands before running them. Avoid destructive commands such as deleting Pods, applying manifests, or changing cluster configuration without a separate approval process.
- The sample knowledge base is intentionally small and introductory. For production use, ingest versioned official documentation and maintain provenance metadata.

## 10. References

- [Langflow documentation](https://docs.langflow.org/)
- [Langflow RAG tutorial](https://docs.langflow.org/chat-with-rag)
- [Kubernetes Concepts](https://kubernetes.io/docs/concepts/)
- [Kubernetes Debugging Pods](https://kubernetes.io/docs/tasks/debug/debug-application/debug-pods/)
