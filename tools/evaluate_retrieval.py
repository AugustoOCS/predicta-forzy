"""Fixed exploratory retrieval set; no LLM calls and no threshold tuning."""
from pathlib import Path
import hashlib
import json
import sys
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.modules.rag.knowledge_base import load_documents
from app.modules.rag.retriever import Retriever
from app.infra.vector_store.embeddings import HashingEmbedder
from app.infra.vector_store.store import InMemoryVectorStore

CASES = [
    ("O que causa desgaste de rolamento?", "MTR-001", ["troubleshooting-falhas", "rolamentos-e-lubrificacao"], ["lubrific"]),
    ("Como corrigir desbalanceamento do rotor?", "MTR-001", ["troubleshooting-falhas"], ["balanceamento"]),
    ("Posso misturar graxas de bases incompativeis?", "MTR-F01", ["rolamentos-e-lubrificacao"], ["nao misturar"]),
    ("O que significa BPFO na pista externa do rolamento?", "MTR-F01", ["rolamentos-e-lubrificacao"], ["pista externa"]),
    ("Qual a zona de severidade da velocidade RMS de vibracao?", "MTR-F01", ["guia-vibracao-iso-10816"], ["zona"]),
    ("Qual a corrente nominal do motor MTR-001?", "MTR-001", ["manual-motor-mtr-001"], ["25,4"]),
    ("Quais cuidados de segurança devo tomar antes de inspecionar o mancal?", "MTR-F01", [], []),
    ("Qual a pressao de operacao do oleo hidraulico da prensa?", None, [], []),
    ("Qual o faturamento da Forzy em 2025?", None, [], []),
    ("Qual o codigo de compra do rolamento do MTR-F02?", "MTR-F02", [], []),
]


def normalize(text):
    return "".join(c for c in unicodedata.normalize("NFKD", text.lower()) if not unicodedata.combining(c))


def main():
    documents = load_documents()
    retriever = Retriever(HashingEmbedder(dim=384), InMemoryVectorStore(), .20)
    retriever.index(documents, 800, 150)
    results = []
    for question, tag, relevant, required in CASES:
        hits = retriever.search(question, 4, asset_tag=tag)
        ids = [h.document_id for h in hits]
        text = normalize(" ".join(h.text for h in hits))
        results.append(dict(question=question, asset_tag=tag, expected_documents=relevant,
                            required_content=required, retrieved=ids, scores=[h.score for h in hits],
                            document_hit=bool(set(ids) & set(relevant)) if relevant else None,
                            content_hit=all(normalize(x) in text for x in required) if relevant else None,
                            abstained=not hits))
    positives = [r for r in results if r["expected_documents"]]
    negatives = [r for r in results if not r["expected_documents"]]
    corpus = ROOT / "backend/app/modules/rag/corpus"
    report = dict(protocol="Exploratory fixed questions; threshold .20 unchanged; top_k=4; not expert-labelled benchmark or LLM evaluation",
                  positive_document_hit_rate=sum(r["document_hit"] for r in positives)/len(positives),
                  positive_content_hit_rate=sum(r["content_hit"] for r in positives)/len(positives),
                  unsupported_abstention_rate=sum(r["abstained"] for r in negatives)/len(negatives),
                  cases=results,
                  corpus=[dict(path=p.relative_to(ROOT).as_posix(), sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in sorted(corpus.glob("*")) if p.is_file()])
    out = ROOT / "docs/evidence/retrieval_evaluation.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k.endswith("rate")}, indent=2))


if __name__ == "__main__":
    main()
