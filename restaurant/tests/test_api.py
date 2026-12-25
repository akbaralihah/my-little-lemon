from django.contrib.auth.models import Group, User
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient, APITestCase

from restaurant.models import CartItem, MenuItem, Order

MENU = '/api/menu-items'
CART = '/api/cart/menu-items'
ORDERS = '/api/orders'
MANAGERS = '/api/groups/manager/users'
CREW = '/api/groups/delivery-crew/users'


class ApiTestCase(APITestCase):
    fixtures = ['demo_menu']

    def setUp(self):
        self.admin = self.make_user('admin', is_staff=True, is_superuser=True)
        self.manager = self.make_user('manager', group='Manager')
        self.crew = self.make_user('crew', group='Delivery Crew')
        self.other_crew = self.make_user('other_crew', group='Delivery Crew')
        self.customer = self.make_user('customer')
        self.other_customer = self.make_user('other_customer')

    def make_user(self, username, group=None, **flags):
        user = User.objects.create(username=username, **flags)
        if group:
            user.groups.add(Group.objects.get(name=group))
        return user

    def call(self, user, method, path, data=None, expect=200):
        client = APIClient()
        if user:
            token, created = Token.objects.get_or_create(user=user)
            client.credentials(HTTP_AUTHORIZATION=f'Token {token.key}')
        response = getattr(client, method)(path, data, format='json')
        self.assertEqual(response.status_code, expect, response.content[:300])
        return response.data

    def order_for(self, user):
        self.call(user, 'post', CART, {'menuitem_id': 3, 'quantity': 2}, 201)
        self.call(user, 'post', CART, {'menuitem_id': 7, 'quantity': 1}, 201)
        return self.call(user, 'post', ORDERS, expect=201)


class AuthenticationTests(ApiTestCase):
    def test_register_login_and_identify(self):
        account = {'username': 'newcomer', 'password': 'long-test-phrase-42', 'email': 'n@example.com'}
        self.call(None, 'post', '/api/users/', account, 201)
        self.call(None, 'post', '/api/users/', account, 400)
        self.call(None, 'post', '/token/login/', {**account, 'password': 'wrong'}, 400)
        token = self.call(None, 'post', '/token/login/', account)['auth_token']
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {token}')
        self.assertEqual(self.client.get('/api/users/me/').data['username'], 'newcomer')

    def test_missing_or_invalid_token_is_401(self):
        for path in (MENU, '/api/categories', CART, ORDERS, MANAGERS, CREW):
            self.call(None, 'get', path, expect=401)
        self.client.credentials(HTTP_AUTHORIZATION='Token invalid')
        self.assertEqual(self.client.get(MENU).status_code, 401)


class GroupTests(ApiTestCase):
    def test_managers_and_admins_manage_members(self):
        self.call(self.admin, 'post', MANAGERS, {'username': 'customer'}, 201)
        self.assertEqual([u['username'] for u in self.call(self.manager, 'get', MANAGERS)], ['manager', 'customer'])
        self.call(self.manager, 'post', CREW, {'username': 'other_customer'}, 201)
        self.assertIn('other_customer', [u['username'] for u in self.call(self.manager, 'get', CREW)])
        self.call(self.manager, 'delete', f'{CREW}/{self.other_customer.id}', expect=204)
        self.call(self.manager, 'delete', f'{CREW}/{self.other_customer.id}', expect=404)
        self.call(self.manager, 'post', MANAGERS, {'username': 'ghost'}, 400)

    def test_other_roles_are_forbidden(self):
        for user in (self.customer, self.crew):
            for path in (MANAGERS, CREW):
                self.call(user, 'get', path, expect=403)
                self.call(user, 'post', path, {'username': user.username}, 403)
                self.call(user, 'delete', f'{path}/{self.manager.id}', expect=403)


class MenuTests(ApiTestCase):
    new_item = {'title': 'Baked Feta', 'price': '8.90', 'category_id': 1}

    def test_customer_and_crew_only_read(self):
        for user in (self.customer, self.crew):
            self.call(user, 'get', MENU)
            self.call(user, 'get', f'{MENU}/1')
            self.call(user, 'get', '/api/categories')
            self.call(user, 'post', MENU, self.new_item, 403)
            self.call(user, 'put', f'{MENU}/1', self.new_item, 403)
            self.call(user, 'patch', f'{MENU}/1', {'featured': True}, 403)
            self.call(user, 'delete', f'{MENU}/1', expect=403)
            self.call(user, 'post', '/api/categories', {'title': 'X', 'slug': 'x'}, 403)

    def test_manager_and_admin_write(self):
        for user in (self.manager, self.admin):
            path = f"{MENU}/{self.call(user, 'post', MENU, self.new_item, 201)['id']}"
            self.assertEqual(self.call(user, 'put', path, {**self.new_item, 'price': '9.10'})['price'], '9.10')
            self.assertIs(self.call(user, 'patch', path, {'featured': True})['featured'], True)
            self.call(user, 'delete', path, expect=204)
            self.call(user, 'get', path, expect=404)
        self.call(self.manager, 'post', '/api/categories', {'title': 'Drinks', 'slug': 'drinks'}, 201)

    def test_invalid_prices_are_rejected(self):
        for price in ('-5', '0', 'abc'):
            self.call(self.manager, 'post', MENU, {**self.new_item, 'price': price}, 400)
            self.call(self.manager, 'patch', f'{MENU}/1', {'price': price}, 400)

    def test_ordered_menu_item_cannot_be_deleted(self):
        self.order_for(self.customer)
        self.call(self.manager, 'delete', f'{MENU}/3', expect=409)

    def titles(self, query):
        return [item['title'] for item in self.call(self.customer, 'get', f'{MENU}?{query}')['results']]

    def test_filter_search_sort_and_pagination(self):
        self.assertEqual(self.titles('category=desserts'), ['Lemon Tart', 'Panna Cotta'])
        self.assertEqual(self.titles('max_price=7'), ['Hummus', 'Panna Cotta'])
        self.assertEqual(self.titles('search=lemon'), ['Lemon Risotto', 'Lemon Tart'])
        self.assertEqual(self.titles('ordering=price')[:3], ['Hummus', 'Panna Cotta', 'Lemon Tart'])
        self.assertEqual(self.titles('ordering=-price')[0], 'Sea Bass')
        self.assertEqual((len(self.titles('page=1')), len(self.titles('page=2'))), (5, 3))
        self.call(self.customer, 'get', f'{MENU}?page=9', expect=404)


class CartTests(ApiTestCase):
    def test_server_sets_owner_and_prices(self):
        line = self.call(self.customer, 'post', CART, {
            'menuitem_id': 3, 'quantity': 2, 'user': self.other_customer.id, 'unit_price': '0.01', 'price': '0.01',
        }, 201)
        self.assertEqual((line['user'], line['unit_price'], line['price']), (self.customer.id, '16.00', '32.00'))
        self.assertEqual(self.call(self.other_customer, 'get', CART), [])

    def test_adding_twice_raises_quantity(self):
        self.call(self.customer, 'post', CART, {'menuitem_id': 3, 'quantity': 2}, 201)
        line = self.call(self.customer, 'post', CART, {'menuitem_id': 3, 'quantity': 1}, 201)
        self.assertEqual((line['quantity'], line['price']), (3, '48.00'))
        self.assertEqual(len(self.call(self.customer, 'get', CART)), 1)

    def test_clear_only_affects_own_cart(self):
        for user in (self.customer, self.other_customer):
            self.call(user, 'post', CART, {'menuitem_id': 1, 'quantity': 1}, 201)
        self.call(self.customer, 'delete', CART, expect=204)
        self.assertEqual(self.call(self.customer, 'get', CART), [])
        self.assertEqual(len(self.call(self.other_customer, 'get', CART)), 1)

    def test_invalid_input_and_roles(self):
        for data in ({'menuitem_id': 1, 'quantity': 0}, {'menuitem_id': 999, 'quantity': 1}, {'quantity': 1}):
            self.call(self.customer, 'post', CART, data, 400)
        for user in (self.manager, self.crew):
            self.call(user, 'get', CART, expect=403)


class OrderTests(ApiTestCase):
    def test_checkout_converts_cart(self):
        order = self.order_for(self.customer)
        self.assertEqual((order['user'], order['total'], order['status']), (self.customer.id, '39.25', 0))
        self.assertEqual([(i['menuitem_id'], i['quantity'], i['price']) for i in order['items']],
                         [(3, 2, '32.00'), (7, 1, '7.25')])
        self.assertFalse(CartItem.objects.filter(user=self.customer).exists())
        self.call(self.customer, 'post', ORDERS, expect=400)

    def test_customers_see_only_their_orders(self):
        path = f"{ORDERS}/{self.order_for(self.customer)['id']}"
        self.assertEqual(self.call(self.customer, 'get', ORDERS)['count'], 1)
        self.call(self.customer, 'get', path)
        self.assertEqual(self.call(self.other_customer, 'get', ORDERS)['count'], 0)
        self.call(self.other_customer, 'get', path, expect=404)
        self.call(self.customer, 'patch', path, {'status': 1}, 403)
        self.call(self.customer, 'delete', path, expect=403)
        for user in (self.manager, self.crew):
            self.call(user, 'post', ORDERS, expect=403)

    def test_delivery_workflow(self):
        path = f"{ORDERS}/{self.order_for(self.customer)['id']}"
        self.assertEqual(self.call(self.manager, 'get', ORDERS)['count'], 1)
        self.call(self.crew, 'get', path, expect=404)
        for bad in (self.other_customer.id, 9999, 'abc'):
            self.call(self.manager, 'patch', path, {'delivery_crew': bad}, 400)
        order = self.call(self.manager, 'patch', path, {'delivery_crew': self.crew.id})
        self.assertEqual((order['delivery_crew'], order['status']), (self.crew.id, 0))

        self.assertEqual(self.call(self.crew, 'get', ORDERS)['count'], 1)
        self.assertEqual(self.call(self.other_crew, 'get', ORDERS)['count'], 0)
        self.call(self.other_crew, 'patch', path, {'status': 1}, 404)
        for bad in ({'delivery_crew': self.other_crew.id}, {'status': 1, 'total': '0.01'}, {'status': 5}, {}):
            for method in ('patch', 'put'):
                self.call(self.crew, method, path, bad, 400)
        saved = Order.objects.get()
        self.assertEqual((saved.delivery_crew, saved.status, str(saved.total)), (self.crew, 0, '39.25'))

        self.assertEqual(self.call(self.crew, 'patch', path, {'status': 1})['status'], 1)
        self.call(self.crew, 'delete', path, expect=403)
        self.assertIsNone(self.call(self.manager, 'patch', path, {'delivery_crew': None})['delivery_crew'])
        self.call(self.manager, 'delete', path, expect=204)
        self.assertEqual(MenuItem.objects.count(), 8)
