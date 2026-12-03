"""La suppression d'un compte par son titulaire."""
import io
import shutil
import tempfile
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse
from PIL import Image as PILImage
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from apps.analytics.models import SearchEvent
from apps.catalog.models import Category, Favorite, Product, ProductImage
from apps.messaging.models import Conversation, Message
from apps.messaging.services import SUPPORT_PHONE
from apps.suppliers.models import SupplierProfile

User = get_user_model()
MEDIA = tempfile.mkdtemp(prefix="nogoya_accounts_test_media_")
PASSWORD = "UnMotDePasseSolide9"


def image(name="photo.jpg"):
    buf = io.BytesIO()
    PILImage.new("RGB", (40, 30), (10, 120, 200)).save(buf, format="JPEG")
    return SimpleUploadedFile(name, buf.getvalue(), content_type="image/jpeg")


@override_settings(MEDIA_ROOT=MEDIA)
class DeleteAccountTests(APITestCase):
    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(MEDIA, ignore_errors=True)
        super().tearDownClass()

    def setUp(self):
        cache.clear()
        self.url = reverse("api:auth-delete-account")
        self.category = Category.objects.create(name="Sono")
        self.supplier = User.objects.create_user(
            phone="+22670093001", password=PASSWORD, role=User.Role.SUPPLIER
        )
        self.client_user = User.objects.create_user(
            phone="+22670093002", password=PASSWORD, role=User.Role.VISITOR
        )
        self.other_supplier = User.objects.create_user(
            phone="+22670093003", password=PASSWORD, role=User.Role.SUPPLIER
        )
        self.product = Product.objects.create(
            supplier=SupplierProfile.objects.get(user=self.supplier), category=self.category,
            title="Baffle", price=5000, city="Ouaga", status=Product.Status.APPROVED,
        )
        self.photo = ProductImage.objects.create(product=self.product, image=image())
        self.other_product = Product.objects.create(
            supplier=SupplierProfile.objects.get(user=self.other_supplier), category=self.category,
            title="Micro", price=2000, city="Ouaga", status=Product.Status.APPROVED,
        )
        low, high = sorted([self.supplier, self.client_user], key=lambda u: u.pk)
        self.thread = Conversation.objects.create(participant_low=low, participant_high=high)
        Message.objects.create(conversation=self.thread, sender=self.client_user, body="Dispo samedi ?")
        Favorite.objects.create(user=self.client_user, product=self.product)

    def delete(self, account, password=PASSWORD, **extra):
        self.client.force_authenticate(account)
        # Les fichiers partent après la validation de la transaction : on
        # exécute ces rappels, que le test garde sinon pour lui.
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post(self.url, {"password": password, **extra}, format="json")

    def test_a_supplier_leaves_with_their_listings_and_photos(self):
        photo_path = Path(self.photo.image.path)
        self.assertTrue(photo_path.exists())

        response = self.delete(self.supplier)

        self.assertEqual(response.status_code, 204)
        self.assertFalse(User.objects.filter(pk=self.supplier.pk).exists())
        self.assertFalse(SupplierProfile.objects.filter(user_id=self.supplier.pk).exists())
        self.assertFalse(Product.objects.filter(pk=self.product.pk).exists())
        self.assertFalse(ProductImage.objects.filter(pk=self.photo.pk).exists())
        self.assertFalse(Favorite.objects.filter(product_id=self.product.pk).exists())
        self.assertFalse(Conversation.objects.filter(pk=self.thread.pk).exists())
        self.assertFalse(photo_path.exists(), "la photo d'annonce est restée sur le disque")

    def test_nobody_else_loses_anything(self):
        self.delete(self.supplier)
        self.assertTrue(User.objects.filter(pk=self.client_user.pk).exists())
        self.assertTrue(Product.objects.filter(pk=self.other_product.pk).exists())

    def test_a_client_leaves_with_their_favorites_and_messages(self):
        self.assertEqual(self.delete(self.client_user).status_code, 204)
        self.assertFalse(User.objects.filter(pk=self.client_user.pk).exists())
        self.assertFalse(Favorite.objects.filter(user_id=self.client_user.pk).exists())
        self.assertFalse(Message.objects.filter(sender_id=self.client_user.pk).exists())
        self.assertTrue(Product.objects.filter(pk=self.product.pk).exists())

    def test_searches_stay_but_no_longer_say_who(self):
        SearchEvent.objects.create(query="baffle", normalized_query="baffle", user=self.client_user)
        self.delete(self.client_user)
        self.assertIsNone(SearchEvent.objects.get().user)

    def test_the_avatar_file_goes_too(self):
        self.client_user.avatar = image("moi.jpg")
        self.client_user.save()
        path = Path(self.client_user.avatar.path)
        self.assertTrue(path.exists())
        self.delete(self.client_user)
        self.assertFalse(path.exists())

    def test_a_wrong_password_deletes_nothing(self):
        response = self.delete(self.supplier, password="pas-le-bon")
        self.assertEqual(response.status_code, 400)
        self.assertIn("password", response.data)
        self.assertTrue(User.objects.filter(pk=self.supplier.pk).exists())
        self.assertTrue(Product.objects.filter(pk=self.product.pk).exists())

    def test_the_password_is_required(self):
        self.client.force_authenticate(self.supplier)
        response = self.client.post(self.url, {}, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertTrue(User.objects.filter(pk=self.supplier.pk).exists())

    def test_an_anonymous_request_is_refused(self):
        response = self.client.post(self.url, {"password": PASSWORD}, format="json")
        self.assertEqual(response.status_code, 401)

    def test_the_target_is_always_the_signed_in_account(self):
        # Le compte supprimé est celui du jeton ; un identifiant glissé dans
        # la requête ne change rien.
        response = self.delete(self.client_user, id=self.other_supplier.pk, user=self.other_supplier.pk)
        self.assertEqual(response.status_code, 204)
        self.assertTrue(User.objects.filter(pk=self.other_supplier.pk).exists())
        self.assertFalse(User.objects.filter(pk=self.client_user.pk).exists())

    def test_a_team_account_cannot_delete_itself_here(self):
        staff = User.objects.create_user(phone="+22670093009", password=PASSWORD, is_staff=True)
        support = User.objects.create_user(phone=SUPPORT_PHONE, password=PASSWORD)
        for account in (staff, support):
            self.assertEqual(self.delete(account).status_code, 403)
            self.assertTrue(User.objects.filter(pk=account.pk).exists())

    def test_the_refresh_token_stops_working(self):
        refresh = str(RefreshToken.for_user(self.client_user))
        self.delete(self.client_user)
        self.client.force_authenticate(None)
        response = self.client.post(reverse("api:auth-refresh"), {"refresh": refresh}, format="json")
        self.assertEqual(response.status_code, 401)

    def test_the_terms_acceptance_survives_without_name_or_phone(self):
        # Les conditions promettent de garder cette trace après la fermeture.
        from apps.legal.models import TermsAcceptance

        TermsAcceptance.record(self.client_user)
        former_id = self.client_user.pk
        self.delete(self.client_user)
        trace = TermsAcceptance.objects.get()
        self.assertIsNone(trace.user)
        self.assertEqual(trace.account_number, former_id)
        self.assertNotIn("+226", str(trace))
