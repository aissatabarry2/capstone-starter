## TP10 - Exercice 2 : Gestion des faux positifs

### Résultat de l'analyse Trivy

Le scan de sécurité de l'image Docker capstone-api:ci n'a
détecté aucune vulnérabilité HIGH ou CRITICAL dans le
périmètre analysé, avec l'option ignore-unfixed activée.

Aucun faux positif n'a été identifié.

### Gestion des exceptions

Le fichier .trivyignore permet d'exclure certaines
vulnérabilités après analyse et justification.

Toute exception doit préciser :
- La vulnérabilité concernée (CVE).
- La raison de l'exclusion.
- L'auteur de la décision.
- La date de création.
- La date de réexamen.

Aucune exception réelle n'a été ajoutée.

### Conclusion

Une vulnérabilité ne doit pas être ignorée uniquement
pour obtenir un pipeline CI vert.

## TP10 - Exercice 5 : Triage des alertes de sécurité

### 1. Analyse personnelle

Le scan Trivy de Werkzeug 0.14.1 a détecté
quatre vulnérabilités de sévérité HIGH.

| Alerte | Sévérité | Paquet | Version corrigée | Ma décision | Justification | Échéance |
|---|---|---|---|---|---|---|
| CVE-2019-14322 | HIGH | Werkzeug 0.14.1 | 0.15.5 | Corriger | Vulnérabilité HIGH de type Path Traversal pouvant compromettre l'accès aux fichiers. Une version corrigée existe. | Avant toute mise en production |
| CVE-2019-14806 | HIGH | Werkzeug 0.14.1 | 0.15.3 | Corriger | Le PIN du débogueur présente une faiblesse de sécurité. Même si son exploitation dépend de l'utilisation du débogueur, une version corrigée existe. | Avant toute mise en production |
| CVE-2023-25577 | HIGH | Werkzeug 0.14.1 | 2.2.3 | Corriger | Cette vulnérabilité peut entraîner une consommation excessive des ressources lors du traitement de formulaires contenant de nombreux champs. Elle pourrait affecter la disponibilité de l'application. | Avant la mise en production |
| CVE-2024-34069 | HIGH | Werkzeug 0.14.1 | 3.0.3 | Corriger | Cette vulnérabilité peut permettre l'exécution de code dans certaines conditions liées au débogueur. Une mise à jour est nécessaire pour réduire le risque. | Avant la mise en production |

### Conclusion pour mon analyse personnelle
Après avoir analysé les quatre vulnérabilités HIGH détectées dans Werkzeug 0.14.1, j'ai décidé de toutes les corriger. Même si certaines nécessitent des conditions particulières pour être exploitées, elles présentent des risques pour la sécurité ou la disponibilité de l'application. Une mise à jour vers une version corrigée constitue donc la solution la plus appropriée.

### 2. Analyse assistée par IA

L'IA a été utilisée pour analyser les quatre vulnérabilités
HIGH détectées dans Werkzeug 0.14.1.

Elle recommande de corriger les quatre vulnérabilités
en mettant à jour la dépendance.

### 3. Comparaison critique

Points correctement identifiés par l'IA :
- Les quatre vulnérabilités présentent une sévérité HIGH.
- Des versions corrigées existent.
- La mise à jour de Werkzeug est recommandée.

Limites de l'analyse IA :
- L'IA ne peut pas confirmer si les fonctionnalités
  vulnérables sont réellement utilisées par l'application.
- Elle ne peut pas déterminer si le débogueur est activé.
- Elle ne peut pas garantir qu'une vulnérabilité est
  exploitable dans notre environnement.

### 4. Décision finale

La décision retenue est de corriger les quatre vulnérabilités.

La dépendance Werkzeug 0.14.1 a été remplacée par
Werkzeug>=3.1.3 sur la branche de démonstration.

Après correction, le pipeline de sécurité est redevenu vert.

La branche de démonstration n'a pas été fusionnée.