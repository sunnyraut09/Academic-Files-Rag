
"""
Day 1 / Task 4 helper: inspect real retrieval scores before choosing
any similarity threshold.

Uses the same retrieve_documents() as the app but does NOT call
Gemini for answer generation.

Step 1 - Collect scores:
    python -m backend.inspect_retrieval --file questions.txt --top-k 8 --csv scores.csv

Step 2 - Open scores.csv and fill the `relevant` column:
    1 = chunk helps answer the question
    0 = chunk does not help answer the question

Include questions whose answers are NOT in your documents.

Step 3 - Analyse labelled results:
    python -m backend.inspect_retrieval --analyze scores.csv
"""

import argparse
import csv
import statistics

PREVIEW_CHARS = 140


def collect(questions, top_k, csv_path):
    # Imported here so --analyze works without API keys.
    from backend.hybrid_search import retrieve_documents

    rows = []

    for question in questions:
        documents = retrieve_documents(question, top_k=top_k)
        scores = [
            document["score"]
            for document in documents
            if document["score"] is not None
        ]

        print(f"\nQ: {question}")

        if len(scores) >= 2:
            print(
                f"  top1={scores[0]:.4f} "
                f"gap(1-2)={scores[0] - scores[1]:.4f} "
                f"spread(1-{len(scores)})={scores[0] - scores[-1]:.4f}"
            )

        for rank, document in enumerate(documents, start=1):
            metadata = document["metadata"]
            preview = " ".join(document["text"].split())[:PREVIEW_CHARS]

            score = document["score"]

            score_display = (
                f"{score:.4f}" if score is not None else "N/A"
            )

            print(
                f"  #{rank} {score_display} "
                f"{metadata.get('source', '?')} "
                f"p.{metadata.get('page', '?')} | {preview}"
            )

            rows.append({
                "question": question,
                "rank": rank,
                "score": score,
                "source": metadata.get("source", ""),
                "page": metadata.get("page", ""),
                "text_preview": preview,
                "relevant": "",
            })

    if csv_path:
        if not rows:
            print("No documents retrieved. CSV was not created.")
            return

        with open(
            csv_path,
            "w",
            newline="",
            encoding="utf-8"
        ) as file:
            writer = csv.DictWriter(
                file,
                fieldnames=list(rows[0].keys())
            )
            writer.writeheader()
            writer.writerows(rows)

        print(
            f"\nSaved {len(rows)} rows to {csv_path}. "
            "Fill the 'relevant' column (1/0), then run --analyze."
        )


def describe(name, values):
    if not values:
        print(f"  {name}: no data")
        return

    print(
        f"  {name}: n={len(values)} "
        f"min={min(values):.4f} "
        f"median={statistics.median(values):.4f} "
        f"max={max(values):.4f}"
    )


def analyze(csv_path):
    with open(
        csv_path,
        newline="",
        encoding="utf-8"
    ) as file:
        rows = [
            row
            for row in csv.DictReader(file)
            if row["relevant"].strip() in ("0", "1")
        ]

    if not rows:
        print(
            "No labelled rows found. "
            "Fill the 'relevant' column with 1 or 0."
        )
        return

    for row in rows:
        row["score"] = float(row["score"])
        row["rank"] = int(row["rank"])
        row["relevant"] = int(row["relevant"])

    print("== Chunk-level score distribution")

    describe(
        "relevant chunks",
        [row["score"] for row in rows if row["relevant"]]
    )

    describe(
        "not-relevant chunks",
        [row["score"] for row in rows if not row["relevant"]]
    )

    by_question = {}

    for row in rows:
        by_question.setdefault(row["question"], []).append(row)

    answerable_top1 = []
    unanswerable_top1 = []
    first_hit_ranks = []

    for items in by_question.values():
        items.sort(key=lambda row: row["rank"])

        hits = [
            row["rank"]
            for row in items
            if row["relevant"]
        ]

        if hits:
            answerable_top1.append(items[0]["score"])
            first_hit_ranks.append(min(hits))
        else:
            unanswerable_top1.append(items[0]["score"])

    print(
        "\n== Top-1 score per question "
        "(is a global threshold even possible?)"
    )

    describe("answerable questions", answerable_top1)
    describe("unanswerable questions", unanswerable_top1)

    if answerable_top1 and unanswerable_top1:
        if min(answerable_top1) > max(unanswerable_top1):
            print(
                "  -> The two groups do NOT overlap in this sample. "
                "A threshold between "
                f"{max(unanswerable_top1):.4f} and "
                f"{min(answerable_top1):.4f} would separate them. "
                "Confirm with more questions before trusting it."
            )
        else:
            print(
                "  -> The groups OVERLAP. A single threshold may reject "
                "some answerable questions or accept some unanswerable "
                "ones. Prefer other signals."
            )

    if first_hit_ranks:
        print(
            "\n== Does the right chunk appear in the top k? "
            "(answerable questions only)"
        )

        for k in (1, 3, 5, 8):
            hit_rate = (
                sum(rank <= k for rank in first_hit_ranks)
                / len(first_hit_ranks)
            )
            print(f"  hit@{k}: {hit_rate:.0%}")

    print(
        "\n== Threshold sweep over chunks "
        "(precision/recall if you kept score >= t)"
    )

    total_relevant = sum(
        row["relevant"] for row in rows
    )

    ordered = sorted({
        row["score"]
        for row in rows
    })

    step = max(1, len(ordered) // 10)

    for threshold in ordered[::step]:
        kept = [
            row
            for row in rows
            if row["score"] >= threshold
        ]

        kept_relevant = sum(
            row["relevant"]
            for row in kept
        )

        precision = kept_relevant / len(kept)

        recall = (
            kept_relevant / total_relevant
            if total_relevant
            else 0.0
        )

        print(
            f"  t={threshold:.4f} "
            f"kept={len(kept):3d} "
            f"precision={precision:.0%} "
            f"recall={recall:.0%}"
        )


def main():
    parser = argparse.ArgumentParser(
        description="Inspect real retrieval scores."
    )

    parser.add_argument(
        "questions",
        nargs="*",
        help="Questions to run"
    )

    parser.add_argument(
        "--file",
        help="Text file with one question per line"
    )

    parser.add_argument(
        "--top-k",
        type=int,
        default=8,
        help="Chunks to fetch (inspection only)"
    )

    parser.add_argument(
        "--csv",
        help="Write results to this CSV for labelling"
    )

    parser.add_argument(
        "--analyze",
        help="Analyse a labelled CSV instead of querying"
    )

    args = parser.parse_args()

    if args.analyze:
        analyze(args.analyze)
        return

    questions = list(args.questions)

    if args.file:
        with open(args.file, encoding="utf-8") as file:
            questions += [
                line.strip()
                for line in file
                if line.strip()
            ]

    if not questions:
        parser.error(
            "Give at least one question, --file, or --analyze."
        )

    if args.top_k <= 0:
        parser.error("--top-k must be greater than zero.")

    collect(questions, args.top_k, args.csv)


if __name__ == "__main__":
    main()
