from io import BytesIO

from PIL import Image
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, TransactionTestCase
from rest_framework.test import APIClient
from asgiref.sync import async_to_sync
from channels.testing import WebsocketCommunicator
from rest_framework_simplejwt.tokens import RefreshToken

from mero_wiki.asgi import application
from .models import Conversation, Features, Message, Review, user
from .serializers import ReviewCreateSerializer, UserSerializer


def valid_image_upload(name):
	buffer = BytesIO()
	Image.new("RGB", (2, 2), color="blue").save(buffer, format="JPEG")
	return SimpleUploadedFile(name, buffer.getvalue(), content_type="image/jpeg")


class UserAndSerializerTests(TestCase):
	def test_create_user_normalizes_email_and_hashes_password(self):
		created_user = user.objects.create_user(
			email="Person@Example.COM",
			full_name="Test Person",
			tc=True,
			password="StrongPass1",
		)

		self.assertEqual(created_user.email, "Person@example.com")
		self.assertTrue(created_user.check_password("StrongPass1"))
		self.assertFalse(created_user.is_active)

	def test_user_serializer_rejects_weak_password(self):
		serializer = UserSerializer(data={
			"email": "person@example.com",
			"full_name": "Test Person",
			"tc": True,
			"password": "weak",
			"password2": "weak",
		})

		self.assertFalse(serializer.is_valid())
		self.assertIn("Password must be at least 8 characters", str(serializer.errors))


class FeatureAndReviewTests(TestCase):
	def setUp(self):
		self.owner = user.objects.create_user(
			email="owner@example.com",
			full_name="Feature Owner",
			tc=True,
			password="StrongPass1",
		)
		self.feature = Features.objects.create(
			category="plumber",
			name="Reliable Plumbing",
			profile=SimpleUploadedFile("profile.jpg", b"image-data", content_type="image/jpeg"),
			email="service@example.com",
			phone="+9779812345678",
			description="Residential plumbing service",
			location="Kathmandu",
		)

	def test_feature_accepts_non_com_email(self):
		self.feature.email = "service@example.org"
		self.feature.full_clean()

	def test_average_rating_and_rating_validation(self):
		Review.objects.create(user=self.owner, feature=self.feature, rating=4)
		Review.objects.create(user=self.owner, feature=self.feature, rating=2)

		self.assertEqual(self.feature.average_rating(), 3)
		self.assertFalse(ReviewCreateSerializer(data={"rating": 6}).is_valid())


class AuthenticatedFeatureApiTests(TestCase):
	def setUp(self):
		Features.objects.create(
			category="plumber",
			name="Kathmandu Plumbing",
			profile=SimpleUploadedFile("profile.jpg", b"image-data", content_type="image/jpeg"),
			email="plumber@example.com",
			phone="+9779812345678",
			description="Emergency plumbing service",
			location="Kathmandu",
		)
		Features.objects.create(
			category="teacher",
			name="Pokhara Tutor",
			profile=SimpleUploadedFile("profile.jpg", b"image-data", content_type="image/jpeg"),
			email="tutor@example.com",
			phone="+9779812345678",
			description="Home tutoring",
			location="Pokhara",
		)
		self.client = APIClient()
		self.owner = user.objects.create_user(
			email="professional-reader@example.com",
			full_name="Professional Reader",
			tc=True,
			password="StrongPass1",
		)
		self.client.force_authenticate(user=self.owner)

	def test_professional_profile_data_requires_authentication(self):
		client = APIClient()
		feature = Features.objects.first()

		response = client.get("/user/features/")
		reviews_response = client.get(
			f"/user/features/{feature.id}/reviews/",
		)

		self.assertEqual(response.status_code, 401)
		self.assertEqual(reviews_response.status_code, 401)

	def test_feature_search_filters_by_location(self):
		response = self.client.get("/user/features/", {"location": "Kathmandu"})

		self.assertEqual(response.status_code, 200)
		self.assertEqual([item["name"] for item in response.data], ["Kathmandu Plumbing"])

	def test_locations_are_distinct_and_sorted(self):
		response = self.client.get("/user/locations/")

		self.assertEqual(response.status_code, 200)
		self.assertEqual(response.data, ["Kathmandu", "Pokhara"])


class ProfessionalApplicationApiTests(TestCase):
	def setUp(self):
		self.owner = user.objects.create_user(
			email="professional@example.org",
			full_name="Professional User",
			tc=True,
			password="StrongPass1",
		)
		self.client = APIClient()

	def test_application_requires_authentication(self):
		response = self.client.post("/user/professional-application/", {})

		self.assertEqual(response.status_code, 401)

	def test_authenticated_user_can_create_professional_with_uploaded_photos(self):
		self.client.force_authenticate(user=self.owner)
		response = self.client.post(
			"/user/professional-application/",
			{
				"category": "plumber",
				"name": "Professional User",
				"profile": valid_image_upload("profile.jpg"),
				"cover_photo": valid_image_upload("cover.jpg"),
				"work_photo_1": valid_image_upload("work.jpg"),
				"phone": "+9779812345678",
				"description": "Experienced residential plumber",
				"location": "Kathmandu",
				"is_available": "true",
				"email": "someone-else@example.com",
			},
			format="multipart",
		)

		self.assertEqual(response.status_code, 201, response.data)
		feature = Features.objects.get(pk=response.data["id"])
		self.assertEqual(feature.email, self.owner.email)
		self.assertEqual(feature.category, "plumber")
		self.assertTrue(feature.profile)
		self.assertTrue(feature.cover_photo)
		self.assertTrue(feature.work_photo_1)

	def test_invalid_category_is_rejected(self):
		self.client.force_authenticate(user=self.owner)
		response = self.client.post(
			"/user/professional-application/",
			{
				"category": "not-a-category",
				"name": "Professional User",
				"profile": valid_image_upload("profile.jpg"),
				"cover_photo": valid_image_upload("cover.jpg"),
				"phone": "+9779812345678",
				"description": "Experienced residential plumber",
				"location": "Kathmandu",
			},
			format="multipart",
		)

		self.assertEqual(response.status_code, 400)
		self.assertFalse(Features.objects.exists())

	def test_cover_photo_is_required_for_new_profiles(self):
		self.client.force_authenticate(user=self.owner)
		response = self.client.post(
			"/user/professional-application/",
			{
				"category": "plumber",
				"name": "Professional User",
				"profile": valid_image_upload("profile.jpg"),
				"phone": "+9779812345678",
				"description": "Experienced residential plumber",
				"location": "Kathmandu",
			},
			format="multipart",
		)

		self.assertEqual(response.status_code, 400)
		self.assertIn("cover_photo", response.data)
		self.assertFalse(Features.objects.exists())

	def test_existing_professional_can_update_without_reuploading_profile_photo(self):
		self.client.force_authenticate(user=self.owner)
		profile = Features.objects.create(
			category="plumber",
			name="Old Name",
			profile="photos/existing.jpg",
			cover_photo="photos/existing-cover.jpg",
			email=self.owner.email,
			phone="+9779812345678",
			description="Old description",
			location="Kathmandu",
		)

		response = self.client.post(
			"/user/professional-application/",
			{
				"category": "electrician",
				"name": "Updated Name",
				"phone": "+9779812345678",
				"description": "Updated description",
				"location": "Pokhara",
				"is_available": "true",
			},
			format="multipart",
		)

		self.assertEqual(response.status_code, 200, response.data)
		profile.refresh_from_db()
		self.assertEqual(profile.name, "Updated Name")
		self.assertEqual(profile.category, "electrician")
		self.assertEqual(profile.profile.name, "photos/existing.jpg")
		self.assertEqual(profile.cover_photo.name, "photos/existing-cover.jpg")


class ProfessionalMessagingApiTests(TestCase):
	def setUp(self):
		self.professional = user.objects.create_user(
			email="professional@example.com",
			full_name="Professional User",
			tc=True,
			password="StrongPass1",
		)
		self.client_user = user.objects.create_user(
			email="client@example.com",
			full_name="Client User",
			tc=True,
			password="StrongPass1",
		)
		self.other_user = user.objects.create_user(
			email="other@example.com",
			full_name="Other User",
			tc=True,
			password="StrongPass1",
		)
		self.feature = Features.objects.create(
			category="plumber",
			name="Professional User",
			profile="photos/professional.jpg",
			email=self.professional.email,
			phone="+9779812345678",
			description="Plumbing",
			location="Kathmandu",
		)
		self.client = APIClient()

	def test_client_can_message_professional_and_only_participants_can_read(self):
		self.client.force_authenticate(user=self.client_user)
		start_response = self.client.post(
			"/user/messages/conversations/",
			{"professional_id": self.feature.id},
			format="json",
		)
		self.assertEqual(start_response.status_code, 201)
		conversation_id = start_response.data["id"]

		message_response = self.client.post(
			f"/user/messages/conversations/{conversation_id}/",
			{"body": "Hello, are you available?"},
			format="json",
		)
		self.assertEqual(message_response.status_code, 201)
		self.assertTrue(message_response.data["id"])
		self.assertEqual(Message.objects.count(), 1)

		self.client.force_authenticate(user=self.other_user)
		forbidden_response = self.client.get(
			f"/user/messages/conversations/{conversation_id}/",
		)
		self.assertEqual(forbidden_response.status_code, 404)

		self.client.force_authenticate(user=self.professional)
		inbox_response = self.client.get("/user/messages/conversations/")
		self.assertEqual(inbox_response.status_code, 200)
		self.assertEqual(inbox_response.data[0]["other_name"], self.client_user.full_name)
		message_list = self.client.get(
			f"/user/messages/conversations/{conversation_id}/",
		)
		self.assertEqual(message_list.status_code, 200)
		self.assertIsNotNone(message_list.data["messages"][0]["read_at"])

	def test_user_cannot_start_conversation_with_own_professional_profile(self):
		self.client.force_authenticate(user=self.professional)

		response = self.client.post(
			"/user/messages/conversations/",
			{"professional_id": self.feature.id},
			format="json",
		)

		self.assertEqual(response.status_code, 400)
		self.assertFalse(Conversation.objects.exists())


class ProfessionalMessagingWebSocketTests(TransactionTestCase):
	def setUp(self):
		self.professional = user.objects.create_user(
			email="ws-professional@example.com",
			full_name="WS Professional",
			tc=True,
			password="StrongPass1",
		)
		self.professional.is_active = True
		self.professional.save(update_fields=["is_active"])
		self.client_user = user.objects.create_user(
			email="ws-client@example.com",
			full_name="WS Client",
			tc=True,
			password="StrongPass1",
		)
		self.client_user.is_active = True
		self.client_user.save(update_fields=["is_active"])
		feature = Features.objects.create(
			category="plumber",
			name="WS Professional",
			profile="photos/ws-professional.jpg",
			email=self.professional.email,
			phone="+9779812345678",
			description="Plumbing",
			location="Kathmandu",
		)
		self.conversation = Conversation.objects.create(
			professional=feature,
			client=self.client_user,
		)

	def test_authenticated_participant_can_exchange_messages(self):
		client_token = str(RefreshToken.for_user(self.client_user).access_token)
		professional_token = str(RefreshToken.for_user(self.professional).access_token)
		client_communicator = WebsocketCommunicator(
			application,
			f"/ws/messages/{self.conversation.id}/",
			subprotocols=["merowiki", f"jwt.{client_token}"],
			headers=[(b"origin", b"http://localhost")],
		)
		professional_communicator = WebsocketCommunicator(
			application,
			f"/ws/messages/{self.conversation.id}/",
			subprotocols=["merowiki", f"jwt.{professional_token}"],
			headers=[(b"origin", b"http://localhost")],
		)

		async def exchange_message():
			client_connected, client_protocol = await client_communicator.connect()
			professional_connected, _ = await professional_communicator.connect()
			if not client_connected or not professional_connected:
				return client_connected, client_protocol, None, None
			await client_communicator.send_json_to({"body": "Live hello"})
			client_event = await client_communicator.receive_json_from()
			professional_event = await professional_communicator.receive_json_from()
			await client_communicator.disconnect()
			await professional_communicator.disconnect()
			return client_connected, client_protocol, client_event, professional_event

		connected, protocol, event, delivered_event = async_to_sync(exchange_message)()

		self.assertTrue(connected)
		self.assertEqual(protocol, "merowiki")
		self.assertEqual(event["type"], "message")
		self.assertEqual(event["message"]["body"], "Live hello")
		self.assertEqual(delivered_event["message"]["body"], "Live hello")
		self.assertEqual(Message.objects.get().sender, self.client_user)

	def test_unauthenticated_socket_is_rejected(self):
		communicator = WebsocketCommunicator(
			application,
			f"/ws/messages/{self.conversation.id}/",
			subprotocols=["merowiki"],
			headers=[(b"origin", b"http://localhost")],
		)

		connected, close_code = async_to_sync(communicator.connect)()

		self.assertFalse(connected)
		self.assertEqual(close_code, 4403)