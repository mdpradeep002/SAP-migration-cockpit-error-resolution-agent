"""
core.odata_client — Direct S/4HANA OData client (no Agent Gateway required).

Supports:
  • SAP Business Accelerator Hub sandbox  → set S4HANA_API_KEY (APIKey header)
  • Real S/4HANA Cloud or on-premise      → set S4HANA_USERNAME + S4HANA_PASSWORD (basic auth)

All calls are GET only. $filter/$select/$top are supported; $top is capped at 100.
Paging uses @odata.nextLink automatically.

Environment variables
---------------------
S4HANA_BASE_URL       Required. e.g. https://my000000.s4hana.cloud.sap
S4HANA_API_KEY        Optional. APIKey header (Business Accelerator Hub sandbox).
S4HANA_USERNAME       Optional. Basic-auth username (real system).
S4HANA_PASSWORD       Optional. Basic-auth password (real system).
S4HANA_VERIFY_SSL     Optional. Set to "false" to skip TLS verification (dev only).
"""
from __future__ import annotations
import logging
import os
from typing import Any, Optional
from urllib.parse import urljoin

logger = logging.getLogger(__name__)

# Whitelisted OData service paths — no calls outside these are allowed
_ALLOWED_PATHS = {
    "API_PRODUCT_SRV",
    "API_CLFN_PRODUCT_SRV",
    "API_BUSINESS_PARTNER",
    "API_GLACCOUNTINCHARTOFACCOUNTS_SRV",
    "API_COSTCENTER_SRV",
    "API_PROFITCENTER_SRV",
    "CE_FIXEDASSET_0001",
    "API_BANKDETAIL_SRV",
}

_MAX_TOP = 100  # hard cap on page size


class S4ODataClient:
    """
    Thin httpx-based OData client for the 8 whitelisted S/4HANA APIs.

    Usage::

        client = S4ODataClient()          # reads env vars
        result = await client.get(
            service="API_PRODUCT_SRV",
            entity_set="A_Product",
            params={"$filter": "Product eq 'TG-11'", "$top": "5"},
        )
        # result["value"] → list of entity dicts
    """

    def __init__(
        self,
        base_url: Optional[str] = None,
        api_key: Optional[str] = None,
        username: Optional[str] = None,
        password: Optional[str] = None,
        verify_ssl: Optional[bool] = None,
        timeout: float = 30.0,
    ) -> None:
        self._base_url = (base_url or os.environ.get("S4HANA_BASE_URL", "")).rstrip("/")
        if not self._base_url:
            raise ValueError(
                "S4HANA_BASE_URL is required. Set it in .env or pass base_url=... "
                "to S4ODataClient()."
            )
        self._api_key = api_key or os.environ.get("S4HANA_API_KEY")
        self._username = username or os.environ.get("S4HANA_USERNAME")
        self._password = password or os.environ.get("S4HANA_PASSWORD")
        raw_verify = verify_ssl if verify_ssl is not None else os.environ.get("S4HANA_VERIFY_SSL", "true")
        self._verify_ssl = str(raw_verify).lower() not in ("false", "0", "no")
        self._timeout = timeout

    def _build_headers(self) -> dict[str, str]:
        headers = {"Accept": "application/json", "Content-Type": "application/json"}
        if self._api_key:
            headers["APIKey"] = self._api_key
        return headers

    def _build_auth(self):
        if self._username and self._password:
            return (self._username, self._password)
        return None

    async def get(
        self,
        service: str,
        entity_set: str,
        params: Optional[dict[str, str]] = None,
        key: Optional[str] = None,
    ) -> dict[str, Any]:
        """
        Perform a GET request against *service*/*entity_set*.

        Parameters
        ----------
        service : str
            OData service name, e.g. ``"API_PRODUCT_SRV"``. Must be whitelisted.
        entity_set : str
            Entity set or navigation property, e.g. ``"A_Product"``.
        params : dict, optional
            OData query parameters: ``$filter``, ``$select``, ``$top``, ``$skip``, etc.
            ``$top`` is silently capped at :data:`_MAX_TOP`.
        key : str, optional
            OData key predicate appended to entity_set, e.g. ``"Product='TG-11'"``.
            When provided, returns a single-entity dict instead of a collection.

        Returns
        -------
        dict
            Parsed JSON response.  For collections, the ``"value"`` key holds the list.
        """
        try:
            import httpx
        except ImportError as exc:
            raise ImportError(
                "httpx is required for S4ODataClient. "
                "Add 'httpx' to requirements.txt and reinstall."
            ) from exc

        if service not in _ALLOWED_PATHS:
            raise PermissionError(
                f"Service '{service}' is not on the allowed-API whitelist. "
                f"Permitted: {sorted(_ALLOWED_PATHS)}"
            )

        # Build URL
        path = f"/sap/opu/odata/sap/{service}/{entity_set}"
        if key:
            path = f"{path}({key})"
        url = urljoin(self._base_url + "/", path.lstrip("/"))

        # Cap $top
        query: dict[str, str] = dict(params or {})
        if "$top" in query:
            try:
                query["$top"] = str(min(int(query["$top"]), _MAX_TOP))
            except ValueError:
                query["$top"] = str(_MAX_TOP)

        logger.debug("S4ODataClient GET %s params=%s", url, query)

        async with httpx.AsyncClient(
            verify=self._verify_ssl, timeout=self._timeout
        ) as client:
            response = await client.get(
                url,
                headers=self._build_headers(),
                auth=self._build_auth(),
                params=query,
            )

        if response.status_code == 404:
            return {"value": [], "@odata.count": 0}
        response.raise_for_status()
        return response.json()

    async def get_all_pages(
        self,
        service: str,
        entity_set: str,
        params: Optional[dict[str, str]] = None,
        max_pages: int = 10,
    ) -> list[dict[str, Any]]:
        """
        Fetch all pages of a collection using ``@odata.nextLink``, up to *max_pages*.

        Each page respects the ``$top`` cap of :data:`_MAX_TOP`.
        """
        try:
            import httpx
        except ImportError as exc:
            raise ImportError("httpx is required for S4ODataClient.") from exc

        results: list[dict[str, Any]] = []
        page_params = dict(params or {})
        if "$top" not in page_params:
            page_params["$top"] = str(_MAX_TOP)

        for _ in range(max_pages):
            page = await self.get(service, entity_set, page_params)
            results.extend(page.get("value", []))
            next_link = page.get("@odata.nextLink")
            if not next_link:
                break
            # Extract $skiptoken from next link
            if "$skiptoken=" in next_link:
                token = next_link.split("$skiptoken=")[1].split("&")[0]
                page_params["$skiptoken"] = token
            else:
                break

        return results
