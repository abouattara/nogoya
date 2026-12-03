"""La suppression d'un compte, à la demande de son titulaire.

Les deux magasins d'applications l'exigent : qui peut créer un compte
depuis l'application doit pouvoir le supprimer depuis l'application. Et la
suppression doit être réelle, pas une désactivation déguisée.

Ce qui part avec le compte, par les cascades de la base :

* le profil fournisseur et **toutes ses annonces**, avec leurs photos,
  leurs critères, les favoris et les demandes qui les visaient ;
* les conversations de la personne, de part et d'autre : un fil sans l'un
  de ses deux membres n'a plus de sens, et ses messages contiennent les
  données de celui qui part ;
* ses demandes de mise en relation, ses favoris, ses directs, ses
  notifications et les jetons de notification de ses téléphones.

Ce qui reste, sans nom ni téléphone :

* les vues d'annonce et les recherches, dont le lien vers le compte passe
  à vide. Elles ne disent plus qui, seulement combien ;
* la trace des conditions acceptées (numéro de l'ancien compte, date,
  version), que les conditions promettent de garder pour la durée de
  prescription.

Les fichiers ne suivent pas les lignes d'eux-mêmes. Les pièces jointes des
messages ont leur signal ; la photo de profil, les photos d'annonce et les
vignettes de direct sont retirées ici, une fois la suppression validée.
Ce qui échapperait encore est rattrapé par `prune_media`.
"""
import logging

from django.core.files.storage import default_storage
from django.db import transaction
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken

from apps.catalog.models import ProductImage
from apps.live.models import LiveSession
from apps.messaging.services import SUPPORT_PHONE

logger = logging.getLogger("nogoya.accounts")


def is_team_account(user):
    """Un compte d'équipe ne se supprime pas lui-même depuis l'application.

    Un superutilisateur qui se supprimerait par erreur fermerait la porte
    de l'administration ; le compte du support signe les messages de
    l'équipe. Ces comptes se gèrent depuis l'administration.
    """
    return user.is_staff or user.is_superuser or user.phone == SUPPORT_PHONE


def _stored_files(user):
    """Les fichiers qui appartiennent au compte, hors pièces jointes."""
    names = []
    if user.avatar:
        names.append(user.avatar.name)
    for image, master in ProductImage.objects.filter(
        product__supplier__user=user
    ).values_list("image", "master"):
        names.extend(name for name in (image, master) if name)
    names.extend(
        name
        for name in LiveSession.objects.filter(host=user).values_list("thumbnail", flat=True)
        if name
    )
    return names


def _remove_files(names):
    for name in names:
        try:
            default_storage.delete(name)
        except Exception as exc:  # noqa: BLE001 - un stockage lève n'importe quoi
            # La suppression du compte est faite ; un fichier oublié sera
            # retrouvé par prune_media, il ne doit pas transformer la
            # réponse en erreur.
            logger.warning("Fichier %s non supprimé : %s", name, exc)


def delete_account(user):
    """Supprime le compte et tout ce qui lui appartient."""
    files = _stored_files(user)
    with transaction.atomic():
        # Les jetons d'accès meurent avec le compte (l'authentification ne
        # retrouve plus l'utilisateur) ; les jetons de rafraîchissement, eux,
        # sont mis sur liste noire avant que le lien vers le compte ne passe
        # à vide, pour qu'aucun ne puisse plus rien produire.
        for token in OutstandingToken.objects.filter(user=user):
            BlacklistedToken.objects.get_or_create(token=token)
        user.delete()
        transaction.on_commit(lambda: _remove_files(files))
