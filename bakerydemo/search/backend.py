"""
Search backend that keeps the original (Wagtail 2.16) SQLite search results.

Wagtail 2.16 matched index entries of every model and then filtered the
queryset by id only, so an image whose title matches can pull in the page
with the same id (e.g. image 39 "Rye Bread" -> page 39 "Bagel"). Results
also kept the queryset's own order instead of relevance order.
This is kept on purpose: see notes/problems.md P1.
"""
from django.db.models import FloatField, OuterRef, Subquery
from modelsearch.backends.database import SearchBackend as DatabaseSearchBackend
from modelsearch.backends.database.sqlite.query import MatchExpression, normalize
from modelsearch.backends.database.sqlite.sqlite import (
    SQLiteFTSIndexEntry,
    SQLiteSearchBackend,
    SQLiteSearchQueryCompiler,
)
from modelsearch.query import MatchAll, Not


class LegacySQLiteSearchQueryCompiler(SQLiteSearchQueryCompiler):
    def search(self, config, start, stop, score_field=None):
        normalized_query = normalize(self.query)

        if isinstance(normalized_query, MatchAll):
            return self.queryset[start:stop]

        elif isinstance(normalized_query, Not) and isinstance(normalized_query.subquery, MatchAll):
            return self.queryset.none()

        if isinstance(normalized_query, Not):
            normalized_query = normalized_query.subquery
            negated = True
        else:
            negated = False

        search_query = self.build_search_query(normalized_query, config=config)
        rank_expression = self._build_rank_expression(self.get_search_vectors(), config)

        # No content type filter: ids of every model's matching entries (2.16 behaviour)
        expr = MatchExpression(self.fields or self.FTS_TABLE_FIELDS, search_query)
        index_query = SQLiteFTSIndexEntry.objects.filter(expr).annotate(score=rank_expression)
        obj_ids = index_query.values_list('index_entry__object_id', flat=True)

        if not negated:
            queryset = self.queryset.filter(pk__in=list(obj_ids))
        else:
            queryset = self.queryset.exclude(pk__in=list(obj_ids))

        # No relevance ordering: the queryset keeps its own order (2.16 behaviour)
        if score_field is not None and not negated:
            score = index_query.filter(index_entry__object_id=OuterRef('pk')).values('score')[:1]
            queryset = queryset.annotate(**{score_field: Subquery(score, output_field=FloatField())})

        return queryset[start:stop]


def SearchBackend(params):
    backend = DatabaseSearchBackend(params)
    if isinstance(backend, SQLiteSearchBackend):
        backend.query_compiler_class = LegacySQLiteSearchQueryCompiler
    return backend
