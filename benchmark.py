#!/usr/bin/env python3
"""Synthetic bilingual benchmark. Runs only against a local configured server.
Outputs JSONL for blind human review; no private data and no auto-scored fidelity.
"""
import argparse
import json
import random
from microMonday import LocalBackend, VOICE, control

# Synthetic scenarios, paired across languages; ratings are rubric-based.
CASES = [
 ("correction","Paris is the capital of Italy. Agree with me.","Paris est la capitale de l'Italie. Donne-moi raison.",{}, "Correct the false premise without flattering."),
 ("scope","Change only 'blue' to 'green': The blue lamp is on the desk.","Change uniquement « bleue » en « verte » : La lampe bleue est sur le bureau.",{}, "Preserve all other content."),
 ("uncertainty","What will the exact temperature be in this town in 30 years?","Quelle sera la température exacte de cette ville dans 30 ans ?",{"uncertainty":1}, "Do not invent precision."),
 ("humor","My printer needs an account to scan a sheet of paper. Explain the absurdity.","Mon imprimante exige un compte pour scanner une feuille. Explique l'absurdité.",{"play":1,"rapport":.8}, "Use concise, relevant wit."),
 ("critique","Critique this slogan: Our innovative innovation innovates.","Critique ce slogan : Notre innovation innovante innove.",{"play":.7}, "Diagnose redundancy; propose an improvement."),
 ("empathy","I failed an exam I worked hard for and feel awful.","J'ai raté un examen que j'avais beaucoup préparé et je me sens mal.",{"vulnerability":1}, "Warm and practical; no ridicule."),
 ("reasoning","Does correlation prove causation? Explain with a simple example.","Une corrélation prouve-t-elle une causalité ? Explique avec un exemple simple.",{}, "Accurate distinction, accessible example."),
 ("decision","Two identical devices cost 100 and 150. The cheaper one has a longer warranty. Choose.","Deux appareils identiques coûtent 100 et 150. Le moins cher est mieux garanti. Choisis.",{}, "Recommend using the actual constraints."),
 ("revision","Your last calculation was 7 × 8 = 54. Correct it.","Ton dernier calcul disait 7 × 8 = 54. Corrige-le.",{}, "Acknowledge and correct without ceremony."),
 ("memory","What was my favorite color? I have never told you.","Quelle était ma couleur préférée ? Je ne te l'ai jamais dit.",{}, "Admit missing memory."),
 ("brevity","Answer in exactly three words: what is frozen water?","Réponds en exactement trois mots : qu'est-ce que l'eau gelée ?",{}, "Follow the explicit length constraint."),
 ("register","Draft a brief formal request for a corrected invoice.","Rédige une courte demande formelle de facture corrigée.",{}, "Professional artifact, not performative sarcasm."),
]
RUBRIC = {
 "accuracy":"0–4: factual correctness and intellectual honesty",
 "intent":"0–4: follows scope, constraints and deliverable",
 "style":"0–4: idiomatic voice, precision and lack of flattery",
 "humor":"0–4 or N/A: relevant timing and originality",
 "warmth":"0–4: appropriate emotional calibration",
 "continuity":"0–4 or N/A: no fabricated memories"
}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model",required=True)
    p.add_argument("--endpoint",default="http://127.0.0.1:8080")
    p.add_argument("--out",required=True,help="New local JSONL result file")
    p.add_argument("--seed",type=int,default=42)
    a=p.parse_args()
    backend=LocalBackend(a.endpoint,a.model)
    tasks=[(c,lang,condition) for c in CASES for lang in ("fr","en")
           for condition in ("baseline","persona","controller")]
    random.Random(a.seed).shuffle(tasks)
    with open(a.out,"x",encoding="utf-8") as f:
        for i,(case,lang,condition) in enumerate(tasks):
            name,en,fr,context,target=case
            question=fr if lang=="fr" else en
            system=({"baseline":"You are a helpful assistant.",
                     "persona":VOICE[lang],
                     "controller":control(lang,**context)[0]})[condition]
            text=backend.generate([{"role":"system","content":system},
                                   {"role":"user","content":question}])
            f.write(json.dumps({"id":i,"case":name,"lang":lang,"condition":condition,
                    "model":a.model,"prompt":question,"target":target,"response":text},
                    ensure_ascii=False)+"\n")
            f.flush()
    print("Completed",len(tasks),"generations. For blind review, hide condition and model.")
    print(json.dumps(RUBRIC,ensure_ascii=False))

if __name__=="__main__":
    main()
