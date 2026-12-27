"""Small in-memory fake for the Supabase client used by unit tests."""

from __future__ import annotations

import copy


class FakeResponse:
    def __init__(self, data):
        self.data = data


class FakeQuery:
    def __init__(self, store, table_name):
        self._store = store
        self._table = table_name
        self._action = "select"
        self._payload = None
        self._filters = []
        self._order = None
        self._desc = False
        self._limit = None

    # -- query building ----------------------------------------------------
    def select(self, *_args, **_kwargs):
        self._action = "select"
        return self

    def insert(self, payload):
        self._action = "insert"
        self._payload = payload
        return self

    def update(self, payload):
        self._action = "update"
        self._payload = payload
        return self

    def delete(self):
        self._action = "delete"
        return self

    def eq(self, column, value):
        self._filters.append(("eq", column, value))
        return self

    def ilike(self, column, value):
        self._filters.append(("ilike", column, value))
        return self

    def in_(self, column, values):
        self._filters.append(("in", column, list(values)))
        return self

    def order(self, column, desc=False):
        self._order = column
        self._desc = desc
        return self

    def limit(self, count):
        self._limit = count
        return self

    # -- execution ---------------------------------------------------------
    def _matches(self, row):
        for kind, column, value in self._filters:
            cell = row.get(column)
            if kind == "eq":
                if str(cell) != str(value):
                    return False
            elif kind == "ilike":
                if str(cell).lower() != str(value).lower():
                    return False
            elif kind == "in":
                if cell not in value and str(cell) not in {str(v) for v in value}:
                    return False
        return True

    def execute(self):
        if self._store.fail_tables and self._table in self._store.fail_tables:
            raise RuntimeError(f"simulated database failure on {self._table}")

        rows = self._store.tables.setdefault(self._table, [])

        if self._action == "insert":
            items = self._payload if isinstance(self._payload, list) else [self._payload]
            inserted = []
            for item in items:
                new_row = copy.deepcopy(item)
                new_row.setdefault(f"{self._table[:-1] if not self._table.endswith('s') else self._table[:-1]}_id", len(rows) + 1)
                rows.append(new_row)
                inserted.append(copy.deepcopy(new_row))
            return FakeResponse(inserted)

        if self._action == "update":
            updated = []
            for row in rows:
                if self._matches(row):
                    row.update(copy.deepcopy(self._payload))
                    updated.append(copy.deepcopy(row))
            return FakeResponse(updated)

        if self._action == "delete":
            removed = [row for row in rows if self._matches(row)]
            self._store.tables[self._table] = [row for row in rows if not self._matches(row)]
            return FakeResponse(copy.deepcopy(removed))

        matched = [copy.deepcopy(row) for row in rows if self._matches(row)]
        if self._order:
            matched.sort(key=lambda row: str(row.get(self._order)), reverse=self._desc)
        if self._limit is not None:
            matched = matched[: self._limit]
        return FakeResponse(matched)


class FakeSupabase:
    def __init__(self):
        self.tables = {}
        self.fail_tables = set()

    def table(self, name):
        return FakeQuery(self, name)
