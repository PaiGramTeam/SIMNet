# Semi-Intransient Matrix Network

[![pre-commit.ci status](https://results.pre-commit.ci/badge/github/PaiGramTeam/SIMNet/main.svg)](https://results.pre-commit.ci/latest/github/PaiGramTeam/SIMNet/main)

Modern API wrapper for Genshin Impact & Honkai: Star Rail built on asyncio and pydantic.

For public Enka.Network showcases, use [enka-showcase](https://github.com/PaiGramTeam/enka-showcase) and import `EnkaClient` from `enka_showcase`.

## Requirements

- Python 3.8+
- httpx2
- Pydantic

## Example

A very simple example of how SIMNet would be used:

```python3
import asyncio
import simnet


async def main():
    cookies = {}  # write your cookies
    player_id = 123456789
    async with simnet.StarRailClient(cookies, player_id=player_id) as client:
        data = await client.get_starrail_user()
        print(f"Player has a total of {data.stats.avatar_num} characters")


asyncio.run(main())
```

## Credits
- [genshin.py](https://github.com/thesadru/genshin.py): fork source
