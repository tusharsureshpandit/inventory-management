"""
Tests for restocking API endpoints.
"""
import pytest


class TestRestockingEndpoints:
    """Test suite for restock recommendation and order endpoints."""

    def test_get_recommendations_missing_budget(self, client):
        """Test that omitting budget returns a validation error."""
        response = client.get("/api/restock-recommendations")
        assert response.status_code == 422

    def test_get_recommendations_zero_budget(self, client):
        """Test that a zero budget returns a validation error."""
        response = client.get("/api/restock-recommendations?budget=0")
        assert response.status_code == 422

    def test_get_recommendations_negative_budget(self, client):
        """Test that a negative budget returns a validation error."""
        response = client.get("/api/restock-recommendations?budget=-100")
        assert response.status_code == 422

    def test_get_recommendations_low_budget(self, client):
        """Test that a low budget returns a subset of items within budget."""
        response = client.get("/api/restock-recommendations?budget=1000")
        assert response.status_code == 200

        data = response.json()
        assert data["total_cost"] <= data["budget"]
        assert data["remaining_budget"] >= 0
        assert len(data["items"]) >= 1

    def test_get_recommendations_high_budget(self, client):
        """Test that a high budget fully funds all eligible items."""
        response = client.get("/api/restock-recommendations?budget=100000")
        assert response.status_code == 200

        data = response.json()
        assert len(data["items"]) == 4
        for item in data["items"]:
            assert item["fully_funded"] is True

    def test_recommendations_sorted_by_urgency(self, client):
        """Test that recommended items are sorted descending by urgency score."""
        response = client.get("/api/restock-recommendations?budget=100000")
        assert response.status_code == 200

        data = response.json()
        urgency_scores = [item["urgency_score"] for item in data["items"]]
        assert urgency_scores == sorted(urgency_scores, reverse=True)

    def test_recommendations_only_include_understocked_items(self, client):
        """Test that every recommended item is genuinely below its reorder point."""
        rec_response = client.get("/api/restock-recommendations?budget=100000")
        assert rec_response.status_code == 200
        rec_data = rec_response.json()

        inv_response = client.get("/api/inventory")
        assert inv_response.status_code == 200
        inventory_by_sku = {item["sku"]: item for item in inv_response.json()}

        assert len(rec_data["items"]) > 0
        for item in rec_data["items"]:
            inv_item = inventory_by_sku[item["sku"]]
            assert inv_item["quantity_on_hand"] < inv_item["reorder_point"]

    def test_recommendations_total_cost_matches_line_totals(self, client):
        """Test that total_cost equals the sum of item line totals."""
        response = client.get("/api/restock-recommendations?budget=100000")
        assert response.status_code == 200

        data = response.json()
        calculated_total = sum(item["line_total"] for item in data["items"])
        assert abs(data["total_cost"] - calculated_total) < 0.01

    def test_create_restock_order(self, client):
        """Test creating a bundled restock order."""
        response = client.post("/api/restock-orders", json={"budget": 10000})
        assert response.status_code == 201

        data = response.json()
        assert data["order_number"].startswith("RSO-")
        assert data["status"] == "Processing"

        calculated_total = sum(item["line_total"] for item in data["items"])
        assert abs(data["total_value"] - calculated_total) < 0.01

    def test_create_restock_order_lead_time(self, client):
        """Test that the created order has a 10-day lead time."""
        from datetime import datetime

        response = client.post("/api/restock-orders", json={"budget": 10000})
        assert response.status_code == 201

        data = response.json()
        order_date = datetime.fromisoformat(data["order_date"])
        expected_delivery = datetime.fromisoformat(data["expected_delivery_date"])
        assert (expected_delivery - order_date).days == 10

    def test_create_restock_order_budget_too_small(self, client):
        """Test that a budget too small for the cheapest eligible item returns 400."""
        response = client.post("/api/restock-orders", json={"budget": 1})
        assert response.status_code == 400

        data = response.json()
        assert "detail" in data

    def test_get_restock_orders_after_posting(self, client):
        """Test that posted restock orders show up, most recent first, and accumulate."""
        first_response = client.post("/api/restock-orders", json={"budget": 10000})
        assert first_response.status_code == 201
        first_order = first_response.json()

        second_response = client.post("/api/restock-orders", json={"budget": 10000})
        assert second_response.status_code == 201
        second_order = second_response.json()

        list_response = client.get("/api/restock-orders")
        assert list_response.status_code == 200

        orders = list_response.json()
        order_ids = [order["id"] for order in orders]
        assert first_order["id"] in order_ids
        assert second_order["id"] in order_ids
        assert order_ids.index(second_order["id"]) < order_ids.index(first_order["id"])
