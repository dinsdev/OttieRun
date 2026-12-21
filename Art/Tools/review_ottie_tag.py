"""Encode the tag, the paired contact views and the short preview."""

from review_ottie_motion import Replay

if __name__ == "__main__":
    Replay(
        "Tag",
        "tag",
        928,
        1107,
        (946, 950, 960, 977, 992, 1020, 1056, 1092),
        webp_all_keyframes=True,
    ).run()
