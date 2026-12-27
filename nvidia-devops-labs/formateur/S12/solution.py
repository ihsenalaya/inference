"""Exemple à montrer uniquement après la tentative Q11."""
import math


def gpu_hours_per_delivery(rows):
    total=0.0
    delivered=set()
    for i, row in enumerate(rows,1):
        try:
            job, g, t, state = (row[k] for k in ("job_id","gpu_count","duration_s","status"))
            if (not isinstance(job,str) or not job.strip() or type(g) is not int or g<=0 or
                type(t) not in (int,float) or not math.isfinite(t) or t<0 or
                state not in ("success","failed","cancelled")):
                raise ValueError
            total+=g*t/3600
            if not math.isfinite(total):
                raise ValueError
            if state=="success":
                delivered.add(job.strip())
        except (ValueError,TypeError,KeyError,OverflowError) as e:
            raise ValueError(f"Tentative invalide à la ligne {i}") from e
    return total/len(delivered) if delivered else None
