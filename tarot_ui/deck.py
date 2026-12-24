"""카드 덱과 앞면 이미지를 관리합니다."""
import random
from pathlib import Path

from PIL import Image

from tarot_ui.mock import CARDS

CARD_IMAGES = Path(__file__).parent / "assets" / "cards"


def shuffle_deck() -> list[dict[str, str | int]]:
    """카드를 정방향으로 준비하고 무작위 순서로 섞습니다."""
    cards = [
        {"id": index, "name": name, "orientation": "정방향"}
        for index, name in enumerate(CARDS)
    ]
    random.shuffle(cards)
    return cards


def card_image(card: dict[str, str | int]) -> Image.Image:
    """카드 앞면 이미지를 정방향으로 반환합니다."""
    image_path = CARD_IMAGES / f"{int(card['id']):02d}.jpg"
    with Image.open(image_path) as image:
        image = image.convert("RGB")
    return image
