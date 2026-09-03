import os


def add_metadata(documents):
    for document in documents:
        source_path = document.metadata.get("source", "")
        page_number = document.metadata.get("page_label", "")

        document.metadata["source"] = os.path.basename(source_path)
        document.metadata["page"] = page_number

    return documents