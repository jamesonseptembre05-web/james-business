JAMES BUSINESS — VERSION ÉTENDUE

Déploiement
1. Décompressez le ZIP.
2. Envoyez app.py, requirements.txt et render.yaml dans le dépôt GitHub james-business.
3. Sur Render, vérifiez le service et ajoutez ADMIN_PASSWORD (mot de passe fort) dans Environment.
4. render.yaml configure un disque persistant /var/data. Vérifiez que votre offre Render autorise le disque.
5. Redéployez.

Admin: /admin/login — identifiant défini par ADMIN_USERNAME (par défaut admin), mot de passe ADMIN_PASSWORD.
Ne mettez JAMAIS le mot de passe dans GitHub.

Déjà inclus: catalogue, recherche, panier, commandes, suivi, comptes clients, points fidélité (affichage), avis modérés, formulaire contact, rendez-vous, réclamations/SAV, candidatures revendeurs, gestion produits/stock/images, statuts commandes, coupons (gestion), export CSV, facture imprimable en PDF via navigateur, langues FR/HT/EN/ES, mode sombre, bouton WhatsApp, carte Google Maps, base SQLite, formulaires avec jeton CSRF, mots de passe clients hachés, cookies sécurisés configurables, PWA de base.

Informations business:
JAMES BUSINESS — Delmas 33, près de l’Hôpital La Paix, Haïti.
NatCash 33699916 / MonCash 47827134 — Septembre Jameson.
WhatsApp 33699916.
Model 180, 7.5 HP: 65 000 GDS. Model 150 et pièces: prix sur demande.
Cravates Set 7: 600 USD; Set 6: 500 USD.

LIMITES IMPORTANTES
- Les paiements NatCash/MonCash sont saisis puis vérifiés manuellement; aucune API bancaire n'est connectée.
- Le fichier facture est une page imprimable que le navigateur peut enregistrer en PDF; une bibliothèque PDF serveur n'est pas incluse.
- Coupons sont créés dans l'admin mais leur application automatique à la commande n'est pas encore activée.
- Le catalogue propose un comparateur simple; wishlist est liée au compte mais sa page de consultation n'est pas encore finalisée.
- Points fidélité sont affichés mais les règles d'attribution/échange ne sont pas activées.
- Les notifications email/SMS/WhatsApp automatiques, CRM complet, multi-admin à permissions granulaires, QR codes, analytics avancés, sauvegardes automatiques, calculateur de livraison, chatbot IA et synchronisation de stock multi-sites nécessitent intégrations et configuration supplémentaires.
- Cette version est une base fonctionnelle étendue, pas une certification de sécurité ni une garantie de production. Testez avant usage commercial. Pour production, ajoutez limitation de tentatives partagée, validation/échappement renforcés, sauvegardes, surveillance et revue de sécurité.
