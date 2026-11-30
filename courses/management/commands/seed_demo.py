from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.core.management.base import BaseCommand

from courses.models import Choice, Course, Lesson, Question, Quiz

User = get_user_model()

# Demo accounts only. Change or delete them before the site goes public.
DEMO_PASSWORD = 'demo12345'

COURSES = [
    {
        'title': 'Python Basics',
        'description': 'A gentle introduction to Python: variables, conditions, loops, and functions.',
        'lessons': [
            {
                'title': 'Lesson 1: Variables and Types',
                'content': (
                    'Python is a high-level language known for readable syntax. '
                    'A variable stores a value and is created when you assign to it, like age = 20. '
                    'Common types are int, float, str, and bool, and Python works out the type automatically.'
                ),
                'quiz': {
                    'title': 'Variables and Types Quiz',
                    'questions': [
                        {
                            'text': 'Which line creates a variable named age holding the number 20?',
                            'choices': [('age = 20', True), ('int age := 20', False), ('var age 20', False)],
                        },
                        {
                            'text': "Which type is the value 'hello'?",
                            'choices': [('str', True), ('int', False), ('bool', False)],
                        },
                    ],
                },
            },
            {
                'title': 'Lesson 2: Conditions and Loops',
                'content': (
                    'An if statement runs code only when a condition is true. '
                    'A for loop repeats code for each item in a sequence, and a while loop repeats '
                    'as long as a condition stays true. Python uses indentation to show which lines '
                    'belong inside a block.'
                ),
                'quiz': {
                    'title': 'Conditions and Loops Quiz',
                    'questions': [
                        {
                            'text': 'How does Python mark the code inside an if block?',
                            'choices': [('By indentation', True), ('By curly braces', False), ('By semicolons', False)],
                        },
                        {
                            'text': 'Which loop repeats once for each item in a list?',
                            'choices': [('for', True), ('if', False), ('def', False)],
                        },
                    ],
                },
            },
            {
                'title': 'Lesson 3: Functions',
                'content': (
                    'A function is a reusable block of code. You define one with the def keyword, '
                    'give it a name and parameters, and use return to send a value back. '
                    'Calling a function runs its code.'
                ),
                'quiz': {
                    'title': 'Functions Quiz',
                    'questions': [
                        {
                            'text': 'Which keyword defines a function in Python?',
                            'choices': [('def', True), ('func', False), ('function', False)],
                        },
                        {
                            'text': 'What does return do in a function?',
                            'choices': [
                                ('Sends a value back to the caller', True),
                                ('Prints the value on screen', False),
                                ('Deletes the function', False),
                            ],
                        },
                    ],
                },
            },
        ],
    },
    {
        'title': 'Web Development Basics',
        'description': 'How the web works, plus the three core languages: HTML, CSS, and JavaScript.',
        'lessons': [
            {
                'title': 'Lesson 1: How the Web Works',
                'content': (
                    'When you open a website, your browser sends a request to a server, and the server '
                    'sends back a response, usually an HTML page. The browser then reads the HTML, CSS, '
                    'and JavaScript to display and run the page.'
                ),
                'quiz': {
                    'title': 'How the Web Works Quiz',
                    'questions': [
                        {
                            'text': 'What does a browser send to a server to get a page?',
                            'choices': [('A request', True), ('A compiler', False), ('A database', False)],
                        },
                        {
                            'text': 'What does the server usually send back?',
                            'choices': [('A response, usually HTML', True), ('A new browser', False), ('A password', False)],
                        },
                    ],
                },
            },
            {
                'title': 'Lesson 2: HTML and CSS',
                'content': (
                    'HTML describes the structure of a page using tags like h1, p, and a. '
                    'CSS controls how the page looks, such as colors, fonts, and spacing.'
                ),
                'quiz': {
                    'title': 'HTML and CSS Quiz',
                    'questions': [
                        {
                            'text': 'Which language describes the structure of a web page?',
                            'choices': [('HTML', True), ('CSS', False), ('SQL', False)],
                        },
                        {
                            'text': 'Which language controls colors and spacing?',
                            'choices': [('CSS', True), ('HTML', False), ('Python', False)],
                        },
                    ],
                },
            },
            {
                'title': 'Lesson 3: JavaScript Basics',
                'content': (
                    'JavaScript makes pages interactive. It can react to clicks, change what is shown '
                    'on the page, and talk to servers. Variables are declared with let or const.'
                ),
                'quiz': {
                    'title': 'JavaScript Basics Quiz',
                    'questions': [
                        {
                            'text': 'What is JavaScript mainly used for on a web page?',
                            'choices': [
                                ('Making it interactive', True),
                                ('Replacing HTML entirely', False),
                                ('Choosing the page colors only', False),
                            ],
                        },
                        {
                            'text': 'Which keyword declares a variable that cannot be reassigned?',
                            'choices': [('const', True), ('let', False), ('var', False)],
                        },
                    ],
                },
            },
        ],
    },
]


def make_user(username, first_name, last_name, group_name, is_staff):
    user, created = User.objects.get_or_create(
        username=username,
        defaults={
            'email': f'{username}@example.com',
            'first_name': first_name,
            'last_name': last_name,
            'is_staff': is_staff,
        },
    )
    if created:
        user.set_password(DEMO_PASSWORD)
        user.save()
    user.groups.add(Group.objects.get(name=group_name))
    return user


class Command(BaseCommand):
    help = 'Create demo accounts and sample courses with lessons and quizzes'

    def handle(self, *args, **options):
        call_command('setup_roles')

        teacher = make_user('demo_teacher', 'Demo', 'Teacher', 'Teacher', is_staff=True)
        make_user('demo_student', 'Demo', 'Student', 'Student', is_staff=False)

        for data in COURSES:
            course, created = Course.objects.get_or_create(
                title=data['title'],
                defaults={
                    'description': data['description'],
                    'teacher': teacher,
                    'is_published': True,
                },
            )
            if not created:
                self.stdout.write(f'Skipped "{course.title}" (already exists).')
                continue

            for order, lesson_data in enumerate(data['lessons'], start=1):
                lesson = Lesson.objects.create(
                    course=course,
                    title=lesson_data['title'],
                    content=lesson_data['content'],
                    order=order,
                )
                quiz = Quiz.objects.create(lesson=lesson, title=lesson_data['quiz']['title'])
                for q in lesson_data['quiz']['questions']:
                    question = Question.objects.create(quiz=quiz, text=q['text'])
                    for text, is_correct in q['choices']:
                        Choice.objects.create(
                            question=question, text=text, is_correct=is_correct
                        )
            self.stdout.write(self.style.SUCCESS(f'Created "{course.title}".'))

        self.stdout.write(
            self.style.SUCCESS(
                f'Done. Demo logins: demo_teacher / demo_student, password "{DEMO_PASSWORD}".'
            )
        )