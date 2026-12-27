"""Run the upstream tests with their temporary directories redirected into the review."""
from tempfile import TemporaryDirectory
from unittest.mock import patch
import pytest
from . import HERE, NOTICE
from research.stream_scale import test_scale


def temp(*args,**kwargs):
    if kwargs.get("dir")==test_scale.HERE:
        kwargs["dir"]=HERE
    return TemporaryDirectory(*args,**kwargs)


if __name__=="__main__":
    print(NOTICE,flush=True)
    with patch.object(test_scale,"TemporaryDirectory",temp):
        raise SystemExit(pytest.main(["-p","no:cacheprovider","-q","--tb=short",
                                     "research/stream_scale","quality/stream_scale_review",
                                     "quality/stream_bound_review"]))
