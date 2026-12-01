## Workshop Sécurité - Partie A

### Trois failles observées sur l'API ouverte
1. **Absence totale d'authentification (lecture et écriture anonymes) :** N'importe quel utilisateur non authentifié pouvait lister, créer ou modifier des expéditions sans fournir d'identifiants.
2. **Suppression libre des ressources (absence d'autorisation / contrôle de propriété) :** Un utilisateur anonyme ou appartenant à une autre entreprise pouvait exécuter `DELETE /api/expeditions/<id>/` et supprimer les données d'un tiers.
3. **Usurpation d'identité / d'entreprise via le corps de la requête (`entreprise` modifiable) :** Le champ `entreprise` étant accepté directement dans le JSON du `POST`, un client malveillant pouvait publier une expédition au nom d'une autre entreprise que la sienne.

### Matrice de tests 401 / 403

| # | Compte | Requête | Attendu | Observé |
|---|---|---|---|---|
| 1 | Anonyme | `GET /api/expeditions/` | 401 | 401 |
| 2 | Token invalide | `GET` avec `Authorization: Token abc` | 401 | 401 |
| 3 | `chargeur_a` | `GET /api/expeditions/` | 200 | 200 |
| 4 | `transporteur_a` | `POST /api/expeditions/` | 403 | 403 |
| 5 | `chargeur_a` | `POST` valide | 201, entreprise = A | 201, entreprise = A |
| 6 | `chargeur_a` | `PATCH` d'une expédition de `chargeur_b` | 403 | 403 |
| 7 | `chargeur_a` | `PATCH` de sa propre expédition | 200 | 200 |
| 8 | `chargeur_a` | `DELETE` de sa propre expédition | 204 | 204 |
| 9 | `admin_a` | `DELETE` d'une expédition de test de `chargeur_b` | 204 | 204 |
| 10 | `transporteur_a` | `DELETE` de n'importe quelle expédition | 403 | 403 |

### Questions de réflexion (Partie A)
1. **Pourquoi le cas 1 renvoie-t-il `401` alors que le cas 4 renvoie `403` ?**
   * **401 Unauthorized** (cas 1) signifie que l'utilisateur n'est **pas authentifié** (identité inconnue ou absente).
   * **403 Forbidden** (cas 4) signifie que l'utilisateur est bien **authentifié** (`transporteur_a`), mais qu'il n'a **pas l'autorisation** (permission `IsChargeur`) d'effectuer cette action.
2. **Que se passe-t-il si `SessionAuthentication` est placé en premier dans `DEFAULT_AUTHENTICATION_CLASSES` ?**
   * Pour le cas 1 (anonyme), DRF renvoie **403 Forbidden** au lieu de **401 Unauthorized**. En effet, DRF utilise la première classe d'authentification pour déterminer l'en-tête `WWW-Authenticate` de la réponse ; comme `SessionAuthentication` ne définit pas cet en-tête (afin d'éviter une popup navigateur), DRF convertit le `401` en `403`.
3. **Un chargeur peut encore modifier le statut de sa propre expédition via `PATCH` (ex. la déclarer « livrée »). Est-ce acceptable ? Que faudrait-il prévoir ?**
   * Non, ce n'est pas acceptable : le cycle de vie d'une expédition (publiée, attribuée, en cours, livrée) doit suivre une machine à états stricte et dépendre des actions métier (acceptation d'offre, confirmation du transporteur/destinataire). Il faudrait passer le champ `statut` en `read_only_fields` dans le serializer et exposer des actions dédiées (ex. `@action` pour changer d'état avec vérification des transitions autorisées et des rôles).

---

## Sécurité

### Matrice des droits finale

| Ressource | Lecture (`GET`) | Création (`POST`) | Modification / Suppression (`PUT`/`PATCH`/`DELETE`) |
|---|---|---|---|
| **Expedition** | Tout utilisateur authentifié | Chargeur, pour sa propre entreprise | Chargeur propriétaire de l'expédition, ou administrateur |
| **Offre** | Transporteur : ses offres<br>Chargeur : offres reçues sur ses expéditions<br>Admin : tout | Transporteur, pour sa propre entreprise, avec son propre véhicule | Transporteur propriétaire de l'offre, ou administrateur |
| **Vehicule** | Tout utilisateur authentifié | Transporteur, pour sa propre entreprise | Transporteur propriétaire du véhicule, ou administrateur |
| **Entreprise** | Tout utilisateur authentifié | Non exposé (405 Method Not Allowed) | Non exposé (405 Method Not Allowed) |

### Comparaison Token DRF et JWT (SimpleJWT)

| Critère | Token DRF | JWT (SimpleJWT) |
|---|---|---|
| **Où est-il vérifié ?** | En base de données (table `authtoken_token` interrogée à chaque requête) | Sans requête en base (*stateless*) : vérification cryptographique de la signature avec la `SECRET_KEY` |
| **Durée de vie** | Illimitée par défaut (n'expire jamais tant qu'il n'est pas supprimé) | Courte pour l'`access` token (ex. 15 min), renouvelable via un `refresh` token (ex. 1 jour) |
| **Comment le révoquer ?** | Suppression immédiate de la ligne correspondante en base de données | Impossible directement pour l'`access` token avant son expiration (nécessite une blacklist sur le `refresh` token et des durées courtes) |
| **Idéal pour...** | Scripts internes, intégrations serveur-à-serveur simples avec révocation immédiate | Applications mobiles, SPA, architectures distribuées / microservices à fort trafic |

### Questions complémentaires (Partie B)
* **Pourquoi ne faut-il jamais mettre d'information secrète dans un JWT ?**
  * Parce que le *header* et le *payload* d'un JWT sont simplement encodés en **Base64URL** et non chiffrés : n'importe qui interceptant le jeton peut le décoder et lire son contenu en clair.
* **Pourquoi un transporteur ne doit-il pas voir les offres de ses concurrents (`/api/expeditions/{id}/offres/`) ?**
  * Pour préserver le secret des affaires et l'équité commerciale : voir les tarifs et conditions proposés par les concurrents permettrait à un transporteur de sous-enchérir artificiellement au détriment d'une concurrence saine.