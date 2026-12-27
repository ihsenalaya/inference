"""Q11. Aucune solution dans ce fichier. À compléter hors connexion."""
def gpu_hours_per_delivery(rows):
    """Entrée, itérable de dictionnaires. Sortie, GPU-h par job distinct réussi.
    Compter la totalité des tentatives. Chaque ligne doit avoir job_id (texte non vide),
    gpu_count (entier strictement positif), duration_s (nombre fini positif ou nul),
    status dans success, failed, cancelled. Refuser les booléens et tout enregistrement
    invalide avec ValueError. Retourner None sans succès, même si du temps a été consommé.
    Écrire des tests pour les échecs, les doublons, les fractions, l'entrée vide et les erreurs.
    """
    raise NotImplementedError


if __name__=="__main__":
    print(gpu_hours_per_delivery([
        dict(job_id="a",gpu_count=2,duration_s=450,status="failed"),
        dict(job_id="a",gpu_count=1,duration_s=1800,status="success"),
        dict(job_id="a",gpu_count=1,duration_s=900,status="success"),
        dict(job_id="b",gpu_count=1,duration_s=1800,status="cancelled")]))
