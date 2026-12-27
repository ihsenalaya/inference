"""Animateur sans réseau. Les réponses et relances ne sont jamais persistées."""
import argparse
import csv
from pathlib import Path
import re
import time

ROOT=Path(__file__).resolve().parent


def cases():
    with (ROOT/"cas.csv").open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f,delimiter=";"))


def branch(reply, case):
    words=reply.lower()
    if re.search(r"\b(always|guarantee|definitely|obviously|never)\b",words):
        return "You sound certain. What observation would prove you wrong?"
    if re.search(r"\b(rollback|roll back|restart|replace|scale|delete|drain|deploy)\b",words):
        return "Before the change you proposed, what would make you stop it?"
    if re.search(r"\b(cost|budget|price|expensive|pay|cheaper)\b",words):
        return "Who carries the risk if your cost assumption is wrong?"
    if re.search(r"\d",words):
        return "How did you choose that number and how would you validate it?"
    if len(words.split()) < 8:
        return "What assumption are you making about the customer's system?"
    return case["relance"]


def ask(prompt):
    while True:
        reply=input("\n"+prompt+"\n> ").strip()
        if reply:
            return reply


def play(number, variant="a", start=None, reader=ask):
    selected=[c for c in cases() if int(c["round"])==number]
    if start is not None:
        if str(start) not in [c["q"] for c in selected]:
            raise ValueError("Question hors entretien")
        selected=[c for c in selected if int(c["q"])>=start]
    log=[]
    for c in selected:
        q=int(c["q"])
        t=time.monotonic()
        answer=reader(f"Q{q} · {c['minutes']} min\n"+c[variant])
        probe=branch(answer,c)
        second=reader(c["indice1"]+"\n"+probe)
        if number==2:
            reader(c["indice2"]+"\n"+branch(second,c) if branch(second,c)!=probe else
                   c["indice2"]+"\nHow does this change your recommendation?")
            if q==11:
                reader("Open entretiens/exercice.py. Write and test your Python function. What did your edge cases show?")
        if q==14:
            reader("The CFO disagrees. Give your 90-second executive recommendation.")
            reader("Now give the engineering team your five-minute technical review.")
        log.append((q,int(time.monotonic()-t)))
    return log


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("round",type=int,choices=[1,2,3])
    p.add_argument("--variante",choices=["a","b"],default="a")
    p.add_argument("--debut",type=int)
    args=p.parse_args()
    try:
        log=play(args.round,args.variante,args.debut)
        print("\nFin de la simulation. À corriger en français avec la grille, puis à reformuler en anglais.")
        for q,elapsed in log:
            print(f"Q{q} · {elapsed} s · non évaluée")
    except (KeyboardInterrupt,EOFError):
        print("\nSéance interrompue, aucune note attribuée. Reprendre par --debut N.")
