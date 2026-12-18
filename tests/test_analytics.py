from app.analytics import product_filter, revenue_pipeline, best_sellers_pipeline, monthly_sales_pipeline
from app.main import validate_object_id, validate_pagination, validate_price_range
from fastapi import HTTPException
from pydantic import ValidationError
import pytest


def test_combined_filter_bounds():
    query = product_filter(min_price=10, max_price=20, text="clavier")
    assert query["price"] == {"$gte": 10, "$lte": 20}
    assert query["$text"] == {"$search": "clavier"}


def test_sales_pipelines_only_include_delivered():
    assert revenue_pipeline()[0] == {"$match": {"status": "delivered"}}
    assert best_sellers_pipeline()[0]["$match"] == {"status": "delivered"}
    assert monthly_sales_pipeline()[0]["$match"] == {"status": "delivered"}


def test_best_sellers_uses_line_items_and_product_lookup():
    pipeline = best_sellers_pipeline()
    assert {"$unwind": "$items"} in pipeline
    assert any("$lookup" in stage for stage in pipeline)


def test_invalid_prices_and_pagination_are_rejected():
    with pytest.raises(HTTPException) as price_error:
        validate_price_range(500, 100)
    assert price_error.value.status_code == 422
    for page, size in [(0, 20), (1, 101), (1, 0)]:
        with pytest.raises(HTTPException):
            validate_pagination(page, size)
    validate_pagination(1, 100)


def test_malformed_object_ids_are_rejected():
    with pytest.raises(HTTPException) as error:
        validate_object_id("not-an-object-id")
    assert error.value.status_code == 422


def test_product_model_rejects_invalid_fields():
    from app.main import ProductIn
    with pytest.raises(ValidationError):
        ProductIn(name="x", category_id="bad", price=0, stock=-1)
