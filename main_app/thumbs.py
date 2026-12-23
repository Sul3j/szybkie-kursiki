"""Pomniejszone kopie WebP zdjęć z /media/ (np. miniatury kursów wideo). Pliki trafiają do media/cache/."""
import logging
import os

from django.conf import settings
from PIL import Image

logger = logging.getLogger(__name__)


def thumb_url(image, width):
    if not image:
        return ''
    try:
        source = image.path
        stem = os.path.splitext(os.path.basename(source))[0]
        name = f'cache/{stem}-{width}-{int(os.path.getmtime(source))}.webp'
        target = os.path.join(settings.MEDIA_ROOT, name)
        if not os.path.exists(target):
            os.makedirs(os.path.dirname(target), exist_ok=True)
            tmp = f'{target}.{os.getpid()}.tmp'
            with Image.open(source) as im:
                im = im.convert('RGB')
                im.thumbnail((width, width * 4))
                im.save(tmp, 'WEBP', quality=80)
            os.replace(tmp, target)
        return settings.MEDIA_URL + name
    except (OSError, ValueError) as err:
        logger.warning('Miniatura %s: %s', image, err)
        return image.url
