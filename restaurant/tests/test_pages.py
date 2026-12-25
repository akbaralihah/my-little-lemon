from datetime import timedelta

from django.contrib.auth.models import User
from django.contrib.staticfiles import finders
from django.test import Client, TestCase
from django.utils import timezone

from restaurant.models import Booking, MenuItem

BOOKINGS = '/api/bookings'


class PageTests(TestCase):
    fixtures = ['demo_menu']

    def test_pages_are_public(self):
        for path, text in (
            ('/', 'SPECIAL OFFER'), ('/about/', 'Mario and Adrian'), ('/menu/', 'Moussaka'),
            ('/menu_item/3/', '$16.00'), ('/book/', 'Make a reservation'), ('/reservations/', 'No bookings'),
        ):
            self.assertContains(self.client.get(path), text)

    def test_unknown_menu_item_is_404(self):
        self.assertEqual(self.client.get('/menu_item/999/').status_code, 404)

    def test_menu_item_shows_description_and_existing_image(self):
        self.assertContains(self.client.get('/menu_item/5/'), 'menu_items/grilled-fish.jpg')
        for item in MenuItem.objects.all():
            self.assertTrue(item.description)
            if item.image:
                self.assertIsNotNone(finders.find(item.image), item.image)

    def test_reservations_page_escapes_names(self):
        Booking.objects.create(
            first_name='<script>x</script>', reservation_date=timezone.localdate(), reservation_slot=14,
        )
        response = self.client.get('/reservations/')
        self.assertContains(response, '&lt;script&gt;x&lt;/script&gt;')
        self.assertContains(response, '2 PM')


class BookingApiTests(TestCase):
    def setUp(self):
        self.today = timezone.localdate()

    def book(self, client=None, **changes):
        data = {'first_name': 'Ali', 'reservation_date': str(self.today), 'reservation_slot': 10, **changes}
        return (client or self.client).post(BOOKINGS, data, content_type='application/json')

    def test_guest_books_and_sees_bookings_of_the_day(self):
        response = self.book()
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()['reservation_time'], '10 AM')
        self.book(reservation_date=str(self.today + timedelta(days=1)))
        listed = self.client.get(BOOKINGS, {'date': str(self.today)}).json()
        self.assertEqual([b['reservation_date'] for b in listed], [str(self.today)])

    def test_taken_slot_is_rejected(self):
        self.book()
        response = self.book(first_name='Vali')
        self.assertEqual(response.status_code, 400)
        self.assertIn('already booked', str(response.json()))
        self.assertEqual(Booking.objects.count(), 1)

    def test_invalid_input_is_rejected(self):
        for changes in (
            {'first_name': ''}, {'reservation_slot': 9}, {'reservation_slot': 20}, {'reservation_date': 'x'},
            {'reservation_date': str(self.today - timedelta(days=1))},
        ):
            self.assertEqual(self.book(**changes).status_code, 400, changes)
        self.assertEqual(self.client.get(BOOKINGS, {'date': 'x'}).status_code, 400)

    def test_logged_in_user_needs_csrf_token(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(User.objects.create(username='ali'))
        self.assertEqual(self.book(client).status_code, 403)
