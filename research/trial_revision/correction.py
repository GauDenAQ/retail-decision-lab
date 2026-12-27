"""Post-hoc correction. Preserve all dated evidence outside this package."""

from copy import deepcopy
from hashlib import sha256
import json

from quality.trial_review import panel
from quality.trial_review.p12 import NOTICE, require


def revise(source, constant):
    """Only a certified zero within every seed authorizes removal of an interval."""
    result=deepcopy(source)
    changes=[]
    for section,groups in source.items():
        if section not in ("methods","differences"):
            continue
        for scene,comparisons in groups.items():
            for name,fields in comparisons.items():
                for field,stats in fields.items():
                    key=".".join((section,scene,name,field))
                    if key not in constant:
                        continue
                    require(stats["se"]>0 and stats["ci95"] is not None,"not an affected interval")
                    new=result[section][scene][name][field]
                    changes.append(dict(path=key,old_se=new["se"],old_ci95=new["ci95"]))
                    new["se"]=0.
                    new["ci95"]=None
    require(len(changes)==len(set(constant))==len(constant),"correction paths")
    return result,changes


def corrected():
    source=panel.read()
    review=panel.verify(source)
    # panel.moment calculates R * sum(z^2) - sum(z)^2 using exact integers.
    # roundoff contains only cells whose variance is exactly zero at every seed.
    corrected,changes=revise(source,review["roundoff"])
    require(len(changes)==27 and all(x["path"].endswith(("trial_loss_k","during_k"))
            for x in changes),"unexpected changes to original study")
    total=0
    for section in ("methods","differences"):
        for scene in corrected[section].values():
            for group in scene.values():
                for cell in group.values():
                    ci=cell["ci95"]
                    require((cell["se"]==0 and ci is None) or
                            (cell["se"]>0 and ci is not None and ci[0]<ci[1]),"collapsed interval")
                    total+=1
    require(total==1482,"missing metrics")
    # Keep only aggregate sections. Raw traces, runtime and source hashes live
    # in the immutable original addressed by this LF-normalized fingerprint.
    return dict(disclaimer=NOTICE,posthoc=True,source_sha256_lf=panel.digest(
                panel.ORIGIN/"development.json"),changed=changes,statistics=total,
                methods=corrected["methods"],differences=corrected["differences"])


def identity(record):
    return sha256(json.dumps(record,sort_keys=True,separators=(",",":"),
                             ensure_ascii=False,allow_nan=False).encode()).hexdigest()

