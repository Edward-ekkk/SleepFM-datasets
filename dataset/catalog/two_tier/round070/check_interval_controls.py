"""Compare interval arithmetic to every start and lag on short synthetic arrays."""
from itertools import combinations
import numpy as np
from recover_pairs import differences, holes, LEADS, support


def expand(intervals):
    return {j for a,b in intervals for j in range(a,b)}


def direct_starts(x, width):
    rows = []
    for pair in combinations(LEADS, 2):
        starts = set()
        for i in range(x.shape[1]-width+1):
            data = x[list(pair), i:i+width]
            if np.isfinite(data).all() and (np.ptp(data, axis=1)>0).all():
                starts.add(i)
        rows.append(starts)
    return rows


def main():
    rng = np.random.default_rng(70)
    for n in range(2, 34):
        width = 5
        arrays = []
        for length in (n,n+3):
            data = rng.integers(0,3,size=(4,length)).astype(float)
            data[rng.random(data.shape)<0.1] = np.nan
            data[:,:4] = 0
            arrays.append(data)
        direct = [direct_starts(x,width) for x in arrays]
        optimized = [support(x,width) for x in arrays]
        for expected, result in zip(direct,optimized):
            assert [expand(z) for z in result] == expected
        lags = {r-q for a,b in zip(*direct) for q in a for r in b}
        intervals = differences(*optimized)
        assert expand(intervals) == lags
        assert expand(holes(-n,n+3,intervals)) == set(range(-n,n+3))-lags
    print("32 paired arrays passed every start and lag check")


if __name__ == "__main__":
    main()
