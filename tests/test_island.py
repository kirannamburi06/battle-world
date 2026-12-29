"""Regression checks for the whole island and a connected simulation."""

import numpy as np
import pytest

from battle_world.landscape import BIOMES, CHUNK, SIZE, generate


def test_grid_chunks_climate_and_seed():
    first = generate(731)
    assert first.tiles.shape == (SIZE, SIZE, 6)
    assert set(np.unique(first.tiles[:, :, 0])) == set(range(len(BIOMES)))
    assert first.tiles[:, :, 3].max() <= 100
    assert first.chunk(15, 15).shape == (CHUNK, CHUNK, 6)
    assert np.shares_memory(first.chunk(0, 0), first.tiles)
    assert not first.tiles.flags.writeable
    with pytest.raises(IndexError):
        first.chunk(16, 0)
    assert generate(731) is first
    assert first.tiles.tobytes() == generate.__wrapped__(731).tiles.tobytes()
    assert first.tiles.tobytes() != generate(456).tiles.tobytes()
