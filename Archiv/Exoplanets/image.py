"""Eine lange Übersicht aus den vier fertigen Bildern zusammensetzen."""

from PIL import Image


def combine_images(paths, target):
    gap = 12
    with Image.open(paths[0]) as first:
        width, height = first.size
    size = (width, len(paths) * (height + gap) - gap)
    with Image.new("RGB", size, "#dce6ea") as overview:
        for i, path in enumerate(paths):
            with Image.open(path) as image:
                overview.paste(image, (0, i * (height + gap)))
        overview.save(target)
