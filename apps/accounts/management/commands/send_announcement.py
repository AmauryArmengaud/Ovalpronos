"""
Django command: python manage.py send_announcement
==================================================
Sends a Brevo template to every active account, e.g. the launch of a new competition.
The template receives `user_name` and `predictions_url`.

Options:
    --template-id N        Brevo template to send (required)
    --without-predictions CODE
                           Only accounts with no prediction yet on that competition (reminder)
    --dry-run              Lists the recipients, sends nothing

Usage:
    python manage.py send_announcement --template-id 7 --dry-run
    python manage.py send_announcement --template-id 8 --without-predictions SIX_NATIONS
"""

from anymail.message import AnymailMessage
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from apps.accounts.models import CustomUser
from apps.matches.models import Competition


class Command(BaseCommand):
    help = "Envoie un modèle Brevo à tous les comptes actifs (annonce d'une compétition, relance)"

    def add_arguments(self, parser):
        parser.add_argument('--template-id', type=int, required=True)
        parser.add_argument('--without-predictions', metavar='CODE')
        parser.add_argument('--dry-run', action='store_true')

    def handle(self, *args, **options):
        users = CustomUser.objects.filter(is_active=True, email__gt='')
        code = options['without_predictions']
        if code:
            competition = Competition.objects.filter(code__iexact=code).first()
            if competition is None:
                raise CommandError(f"Unknown competition: {code}")
            users = users.exclude(predictions__match__competition=competition)

        users = users.distinct().order_by('date_joined')
        if options['dry_run']:
            for user in users:
                self.stdout.write(user.email)
            self.stdout.write(f"{users.count()} recipient(s), nothing sent (dry run).")
            return

        predictions_url = f"{settings.SITE_URL.rstrip('/')}/predictions/"
        sent = failed = 0
        for user in users:
            msg = AnymailMessage(
                to=[user.email],
                from_email=settings.DEFAULT_FROM_EMAIL,
                template_id=options['template_id'],
                merge_global_data={'user_name': user.get_display_name(), 'predictions_url': predictions_url},
            )
            try:
                msg.send()
                sent += 1
            except Exception as e:
                failed += 1
                self.stderr.write(f"Failed for {user.email}: {e}")
        self.stdout.write(f"{sent} sent, {failed} failed.")
