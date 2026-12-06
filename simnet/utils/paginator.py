import asyncio
import contextlib
from collections.abc import Awaitable, Callable
from typing import Any


class WishPaginator:
    """
    A paginator for fetching and processing wish data.

    Attributes:
        end_id (int): The ID of the item to stop fetching at.
        fetch_data (Callable[..., Awaitable[Dict[str, Any]]]): An asynchronous function to fetch the raw data.
    """

    def __init__(
        self,
        end_id: int,
        min_id: int,
        fetch_data: Callable[..., Awaitable[dict[str, Any]]],
        list_key: str = "list",
    ):
        self.end_id = end_id
        self.min_id = min_id
        self.fetch_data = fetch_data
        self.list_key = list_key

    async def get(self, limit: int | None) -> list[dict]:
        """
        Fetches and returns the items up to the specified limit.

        Args:
            limit (int): The maximum number of items to return.

        Returns:
            List[Dict]: The list of fetched items.
        """
        all_items = []
        current_end_id = 0

        while True:
            raw_data = await self.fetch_data(end_id=current_end_id)
            items = raw_data[self.list_key]
            if not items:
                break

            current_end_id = items[-1]["id"]

            filtered_items, need_break = [], False
            for item in items:
                if int(item["id"]) == self.end_id:
                    need_break = True
                    continue
                if self.min_id:
                    with contextlib.suppress(ValueError):
                        if int(item["id"]) <= self.min_id:
                            need_break = True
                            continue
                filtered_items.append(item)
            all_items.extend(filtered_items)

            if "has_more" in raw_data:
                need_break = need_break or raw_data["has_more"] is False
            if need_break:
                break
            if limit and len(all_items) >= limit:
                break

            await asyncio.sleep(1)

        # Return up to the specified limit.
        return all_items[: min(len(all_items), limit)] if limit else all_items
