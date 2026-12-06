from unittest.mock import patch, call

import pytest
from pydantic import ValidationError

import tools
from models import SearchRequest

queries = [
    "ConstraintViolationException: error executing SQL statement",
    "Connection closed while performing TLS negotiation",
]
answers = [
    "ConstraintViolationException: error executing SQL statement means that Hibernate attempted to execute an SQL statement that violates a database constraint.",
    "Connection closed while performing TLS negotiation means that the connection was terminated before the TLS handshake could be completed.",
]


def test_parallel_search():
    with patch.object(tools, "get_search_tool") as mock:
        search = mock.return_value

        search.invoke.side_effect = lambda data: answers[queries.index(data["query"])]

        result = tools.parallel_search.invoke({"queries": queries})

        assert result == [
            {"query": queries[0], "result": answers[0]},
            {"query": queries[1], "result": answers[1]},
        ]

        search.invoke.assert_has_calls(
            [
                call({"query": queries[0]}),
                call({"query": queries[1]}),
            ],
            any_order=True,
        )

        assert search.invoke.call_count == 2
        mock.assert_called_once_with()


def test_parallel_search_error():
    with patch.object(tools, "get_search_tool") as mock:
        search = mock.return_value
        search.invoke.side_effect = Exception("Search failed")

        result = tools.parallel_search.invoke({"queries": [queries[0]]})

        assert result == [{"query": queries[0], "error": "Search failed"}]

        search.invoke.assert_called_once_with({"query": queries[0]})
        mock.assert_called_once_with()


def test_parallel_search_empty_queries_error():
    with pytest.raises(
        ValidationError, match="Value error, queries не можу бути порожнім"
    ):
        tools.parallel_search.invoke({"queries": []})


def test_parallel_search_partial_failure():
    def search_side_effect(data):
        if data["query"] == queries[0]:
            return answers[0]

        raise RuntimeError("Search failed")

    with patch.object(tools, "get_search_tool") as mock:
        search = mock.return_value
        search.invoke.side_effect = search_side_effect

        result = tools.parallel_search.invoke({"queries": queries})

        assert result == [
            {"query": queries[0], "result": answers[0]},
            {"query": queries[1], "error": "Search failed"},
        ]

        assert search.invoke.call_count == 2
        mock.assert_called_once_with()


@pytest.mark.parametrize("count", [0, 11, 100])
def test_parallel_search_invalid_query_count(count):
    with pytest.raises(ValidationError):
        tools.parallel_search.invoke({"queries": ["test query"] * count})


@pytest.mark.parametrize("count", [1, 10])
def test_search_request_valid_count(count):
    request = SearchRequest(queries=["test query"] * count)

    assert len(request.queries) == count


def test_get_service_logs_invalid_level_error():
    with pytest.raises(
        ValidationError,
        match="Input should be 'TRACE', 'DEBUG', 'INFO', 'WARN', 'ERROR' or 'FATAL'",
    ):
        tools.get_service_logs.invoke({"path": "/path/file.txt", "levelIn": ["DANGER"]})


def test_get_service_logs_timestamps_error():
    with pytest.raises(
        ValidationError, match="timestampGte має бути раніше за timestampLte"
    ):
        tools.get_service_logs.invoke(
            {
                "path": "/path/file.txt",
                "timestampGte": "2026-11-24T15:00:00Z",
                "timestampLte": "2026-11-24T10:00:00Z",
            }
        )


def test_generate_incident_report_empty_content_error():
    with pytest.raises(ValidationError, match="content не може бути пустим"):
        tools.generate_incident_report.invoke(
            {"path": "/path/file.txt", "content": "     "}
        )


def test_search_knowledge_success():
    documents = [{"content": "Kafka configuration", "source": "api-service.md"}]

    with patch.object(tools, "retrieve_documents", return_value=documents) as mock:
        result = tools.search_knowledge.invoke({"query": "Kafka configuration"})

        assert result == documents
        mock.assert_called_once()


def test_service_status_success():
    result = tools.service_status.invoke({"service_name": "api-service"})

    assert result["status"] == "degraded"


def test_service_status_not_found():
    result = tools.service_status.invoke({"service_name": "unknown"})

    assert "error" in result


def test_metrics_query_success():
    result = tools.metrics_query.invoke(
        {
            "service": "api-service",
            "metric": "cpu",
            "period": 30,
        }
    )

    assert result["min"] == 72
    assert result["max"] == 98


def test_metrics_query_invalid_metric():
    with pytest.raises(ValidationError):
        tools.metrics_query.invoke(
            {
                "service": "api-service",
                "metric": "unknown",
            }
        )


def test_dns_lookup_success():
    result = tools.dns_lookup.invoke({"domain": "api-service.internal"})

    assert result["resolved"] is True
    assert result["addresses"] == ["10.0.0.10"]


def test_dns_lookup_not_found():
    result = tools.dns_lookup.invoke({"domain": "unknown.internal"})

    assert result["resolved"] is False
    assert result["status"] == "NXDOMAIN"


def test_service_restart_success():
    with patch.dict(
        tools.SERVICE_STATUSES,
        {
            "api-service": {
                "status": "degraded",
                "replicas": 3,
                "healthy_replicas": 2,
                "uptime_seconds": 86400,
            }
        },
        clear=True,
    ):
        result = tools.service_restart.invoke(
            {
                "service_name": "api-gateway",
                "reason": "High CPU usage",
            }
        )

        assert result["service"] == "api-gateway"
        assert result["reason"] == "High CPU usage"
        assert result["status"] == "restarted"
