from sqlalchemy import text


def build_sort_clause(sort_by, direction):
    return text(f"invoices.{sort_by} {direction}")
