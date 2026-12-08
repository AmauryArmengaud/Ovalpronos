from io import StringIO
from unittest.mock import patch

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase

from apps.matches.tests import make_competition, make_match, make_prediction, make_team, make_user


class SendAnnouncementTest(TestCase):

    def setUp(self):
        self.comp = make_competition(code='SIX_NATIONS', is_active=True)
        self.predicted = make_user()
        make_prediction(self.predicted, make_match(self.comp, make_team(), make_team()))
        self.idle = make_user()
        inactive = make_user()
        inactive.is_active = False
        inactive.save()

    def run_command(self, **options):
        out = StringIO()
        call_command('send_announcement', template_id=7, stdout=out, **options)
        return out.getvalue()

    def test_dry_run_lists_active_accounts_and_sends_nothing(self):
        with patch('apps.accounts.management.commands.send_announcement.AnymailMessage') as message:
            out = self.run_command(dry_run=True)
        message.assert_not_called()
        self.assertIn(self.predicted.email, out)
        self.assertIn(self.idle.email, out)
        self.assertIn('2 recipient(s)', out)

    def test_reminder_skips_accounts_with_a_prediction_on_the_competition(self):
        with patch('apps.accounts.management.commands.send_announcement.AnymailMessage') as message:
            out = self.run_command(without_predictions='six_nations')
        self.assertEqual(message.call_count, 1)
        kwargs = message.call_args.kwargs
        self.assertEqual(kwargs['to'], [self.idle.email])
        self.assertEqual(kwargs['template_id'], 7)
        self.assertIn('1 sent, 0 failed', out)

    def test_unknown_competition_is_rejected(self):
        with self.assertRaises(CommandError):
            self.run_command(without_predictions='nope')
