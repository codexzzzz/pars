"""
Parser for upgraded Telegram gifts via Fragment GraphQL API.
Upgraded gifts are collectible NFTs on the TON blockchain.
"""

import asyncio
import logging
from typing import Optional
import aiohttp

logger = logging.getLogger(__name__)

FRAGMENT_GQL = "https://fragment.com/api"
GETGEMS_GQL  = "https://getgems.io/graphql"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json",
}

# Known Telegram Gift NFT collection addresses on TON
GIFT_COLLECTIONS = {
    "limited_gifts": "EQAOl3LD2XLxS_0lkFkiNMlb5bFsQ15EOfSSIJT7Vgr4GKoT",
}


# ──────────────────────────────────────────────────────────────────────────────
# Getgems GraphQL helpers
# ──────────────────────────────────────────────────────────────────────────────

RECENT_NFTS_QUERY = """
query NftItemsByCollection(
  $collectionAddress: String!
  $first: Int!
  $after: String
) {
  nftItemsByCollection(
    collectionAddress: $collectionAddress
    first: $first
    after: $after
    orderBy: { field: deployedAt, direction: DESC }
  ) {
    cursor
    items {
      address
      name
      description
      imagePreview: image { baseUrl }
      attributes {
        traitType
        value
      }
      sale {
        ... on NftSaleFixPrice {
          fullPrice
        }
      }
      collection {
        name
      }
    }
  }
}
"""

SEARCH_NFTS_QUERY = """
query SearchNfts(
  $collectionAddress: String!
  $traits: [NftTraitFilter!]
  $first: Int!
) {
  nftSearch(
    collectionAddress: $collectionAddress
    traits: $traits
    first: $first
    orderBy: { field: deployedAt, direction: DESC }
  ) {
    items {
      address
      name
      description
      imagePreview: image { baseUrl }
      attributes {
        traitType
        value
      }
      sale {
        ... on NftSaleFixPrice {
          fullPrice
        }
      }
    }
  }
}
"""


def _parse_item(raw: dict) -> dict:
    """Normalise a raw Getgems NFT item into a uniform gift dict."""
    attrs: dict[str, str] = {}
    for a in raw.get("attributes") or []:
        key = (a.get("traitType") or "").lower().replace(" ", "_")
        attrs[key] = a.get("value", "")

    price_raw = None
    sale = raw.get("sale")
    if sale and "fullPrice" in sale:
        price_raw = sale["fullPrice"]

    return {
        "id":         raw.get("address", ""),
        "name":       raw.get("name", "Unknown"),
        "image":      (raw.get("imagePreview") or {}).get("baseUrl") or "",
        "collection": (raw.get("collection") or {}).get("name") or "Telegram Gift",
        "color":      attrs.get("backdrop") or attrs.get("background_color") or attrs.get("color") or "",
        "model":      attrs.get("model") or attrs.get("nft_model") or attrs.get("pattern") or "",
        "symbol":     attrs.get("symbol") or attrs.get("emoji") or "",
        "price_ton":  price_raw,
        "attributes": attrs,
        "url":        f"https://getgems.io/nft/{raw.get('address', '')}",
    }


# ──────────────────────────────────────────────────────────────────────────────
# Fragment helpers  (fallback source)
# ──────────────────────────────────────────────────────────────────────────────

FRAGMENT_QUERY = """
query StarGifts($filters: StarGiftsFilters, $after: String) {
  starGifts(filters: $filters, first: 20, after: $after) {
    edges {
      node {
        id
        number
        title
        description
        backdropColor
        patternColor
        model {
          name
          rarity
          imagePreview
        }
        lastTransfer {
          date
          price { amount }
        }
        url
      }
    }
    pageInfo { endCursor hasNextPage }
  }
}
"""


def _parse_fragment_item(node: dict) -> dict:
    model  = node.get("model") or {}
    xfer   = node.get("lastTransfer") or {}
    price  = (xfer.get("price") or {}).get("amount")
    return {
        "id":         str(node.get("id", "")),
        "name":       node.get("title") or model.get("name") or "Gift",
        "image":      model.get("imagePreview") or "",
        "collection": "Telegram Gifts",
        "color":      node.get("backdropColor") or "",
        "model":      model.get("name") or "",
        "symbol":     "",
        "price_ton":  price,
        "attributes": {
            "backdrop_color": node.get("backdropColor") or "",
            "pattern_color":  node.get("patternColor") or "",
            "rarity":         model.get("rarity") or "",
        },
        "url":        node.get("url") or f"https://fragment.com/gift/{node.get('number', '')}",
    }


# ──────────────────────────────────────────────────────────────────────────────
# Public API
# ──────────────────────────────────────────────────────────────────────────────

async def fetch_recent_gifts(
    limit: int = 20,
    color_filter: Optional[str] = None,
    model_filter: Optional[str] = None,
) -> list[dict]:
    """
    Fetch the most recently upgraded/deployed Telegram gift NFTs.
    Tries Fragment first, then falls back to Getgems.
    Returns a list of normalised gift dicts.
    """
    gifts = await _fetch_fragment(limit, color_filter, model_filter)
    if not gifts:
        gifts = await _fetch_getgems(limit, color_filter, model_filter)
    return gifts


async def _fetch_fragment(limit: int, color: Optional[str], model: Optional[str]) -> list[dict]:
    filters: dict = {}
    if color:
        filters["backdropColor"] = color
    if model:
        filters["modelName"] = model

    payload = {
        "query":     FRAGMENT_QUERY,
        "variables": {"filters": filters or None},
    }

    try:
        async with aiohttp.ClientSession(headers=HEADERS) as session:
            async with session.post(
                FRAGMENT_GQL, json=payload, timeout=aiohttp.ClientTimeout(total=15)
            ) as resp:
                if resp.status != 200:
                    logger.warning("Fragment API returned %s", resp.status)
                    return []
                data = await resp.json(content_type=None)
                edges = (
                    data.get("data", {})
                        .get("starGifts", {})
                        .get("edges", [])
                )
                gifts = [_parse_fragment_item(e["node"]) for e in edges if "node" in e]
                logger.info("Fragment returned %d gifts", len(gifts))
                return gifts[:limit]
    except Exception as exc:
        logger.warning("Fragment fetch error: %s", exc)
        return []


async def _fetch_getgems(limit: int, color: Optional[str], model: Optional[str]) -> list[dict]:
    traits = []
    if color:
        traits.append({"traitType": "Backdrop", "values": [color]})
    if model:
        traits.append({"traitType": "Model", "values": [model]})

    # Try each known collection address
    all_gifts: list[dict] = []
    for collection_addr in GIFT_COLLECTIONS.values():
        if traits:
            payload = {
                "query":     SEARCH_NFTS_QUERY,
                "variables": {
                    "collectionAddress": collection_addr,
                    "traits": traits,
                    "first":  limit,
                },
            }
            path = "items"
        else:
            payload = {
                "query":     RECENT_NFTS_QUERY,
                "variables": {
                    "collectionAddress": collection_addr,
                    "first":  limit,
                },
            }
            path = "items"

        try:
            async with aiohttp.ClientSession(headers=HEADERS) as session:
                async with session.post(
                    GETGEMS_GQL, json=payload,
                    timeout=aiohttp.ClientTimeout(total=15)
                ) as resp:
                    if resp.status != 200:
                        continue
                    data = await resp.json(content_type=None)
                    d = data.get("data", {})
                    items = (
                        d.get("nftItemsByCollection", {}).get(path)
                        or d.get("nftSearch", {}).get(path)
                        or []
                    )
                    parsed = [_parse_item(i) for i in items]
                    all_gifts.extend(parsed)
        except Exception as exc:
            logger.warning("Getgems fetch error: %s", exc)

    return all_gifts[:limit]


async def fetch_available_colors() -> list[str]:
    """Return a curated list of known backdrop colours for filter menus."""
    return [
        "🔴 Красный",  "🟠 Оранжевый", "🟡 Жёлтый",
        "🟢 Зелёный",  "🔵 Синий",     "🟣 Фиолетовый",
        "⚫ Чёрный",   "⚪ Белый",      "🩷 Розовый",
        "🩵 Голубой",  "🟤 Коричневый","🌸 Персиковый",
    ]


async def fetch_available_models() -> list[str]:
    """Return known NFT model names for filter menus."""
    return [
        "Плюшевый медведь",  "Золотая рыбка",    "Торт на день рождения",
        "Шампанское",        "Санта Клаус",       "Ёлка",
        "Сердце",            "Корона",            "Алмаз",
        "Ракета",            "Звезда",            "Цветок",
        "Котик",             "Собачка",           "Единорог",
    ]
