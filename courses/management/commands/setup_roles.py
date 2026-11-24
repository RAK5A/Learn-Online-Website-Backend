from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand

# What a Teacher is allowed to do in the admin panel
TEACHER_PERMISSIONS = {
    'course': ['add', 'change', 'view'],
    'lesson': ['add', 'change', 'delete', 'view'],
    'quiz': ['add', 'change', 'delete', 'view'],
    'question': ['add', 'change', 'delete', 'view'],
    'choice': ['add', 'change', 'delete', 'view'],
    'enrollment': ['view'],
    'lessonprogress': ['view'],
    'attempt': ['view'],
}


class Command(BaseCommand):
    help = 'Create the Student and Teacher groups with their permissions'

    def handle(self, *args, **options):
        Group.objects.get_or_create(name='Student')
        teacher, _ = Group.objects.get_or_create(name='Teacher')

        codenames = [
            f'{action}_{model}'
            for model, actions in TEACHER_PERMISSIONS.items()
            for action in actions
        ]
        permissions = Permission.objects.filter(
            content_type__app_label='courses', codename__in=codenames
        )
        teacher.permissions.set(permissions)

        self.stdout.write(
            self.style.SUCCESS(
                f'Teacher group ready with {permissions.count()} permissions.'
            )
        )