from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Course, Enrollment, Lesson, LessonProgress, Quiz, Attempt
from .permissions import IsStudent
from .serializers import (
    CourseDetailSerializer,
    CourseListSerializer,
    MyCourseSerializer,
    RegisterSerializer,
    QuizStudentSerializer,
    AttemptSerializer,
)


class CourseListView(generics.ListAPIView):
    queryset = Course.objects.filter(is_published=True).order_by('-created_at')
    serializer_class = CourseListSerializer
    permission_classes = [permissions.AllowAny]


class CourseDetailView(generics.RetrieveAPIView):
    queryset = Course.objects.filter(is_published=True)
    serializer_class = CourseDetailSerializer
    permission_classes = [permissions.AllowAny]


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]


class EnrollView(APIView):
    permission_classes = [IsStudent]

    def post(self, request, pk):
        course = get_object_or_404(Course, pk=pk, is_published=True)
        _, created = Enrollment.objects.get_or_create(
            student=request.user, course=course
        )
        return Response(
            {'enrolled': True},
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class MyCoursesView(generics.ListAPIView):
    serializer_class = MyCourseSerializer
    permission_classes = [IsStudent]

    def get_queryset(self):
        return Course.objects.filter(
            enrollments__student=self.request.user, is_published=True
        ).order_by('-created_at')


class CourseLearnView(APIView):
    """Full course with lesson content. Enrolled students only."""

    permission_classes = [IsStudent]

    def get(self, request, pk):
        course = get_object_or_404(Course, pk=pk, is_published=True)
        if not Enrollment.objects.filter(student=request.user, course=course).exists():
            raise PermissionDenied('You are not enrolled in this course.')

        completed_ids = set(
            LessonProgress.objects.filter(
                student=request.user, lesson__course=course
            ).values_list('lesson_id', flat=True)
        )
        lessons = [
            {
                'id': lesson.id,
                'title': lesson.title,
                'content': lesson.content,
                'order': lesson.order,
                'completed': lesson.id in completed_ids,
                'has_quiz': hasattr(lesson, 'quiz'),
            }
            for lesson in course.lessons.select_related('quiz')
        ]
        return Response({
            'id': course.id,
            'title': course.title,
            'description': course.description,
            'lessons': lessons,
        })


class LessonCompleteView(APIView):
    """POST marks a lesson complete, DELETE undoes it."""

    permission_classes = [IsStudent]

    def get_lesson(self, request, pk, lesson_id):
        lesson = get_object_or_404(
            Lesson, pk=lesson_id, course_id=pk, course__is_published=True
        )
        if not Enrollment.objects.filter(student=request.user, course_id=pk).exists():
            raise PermissionDenied('You are not enrolled in this course.')
        return lesson

    def post(self, request, pk, lesson_id):
        lesson = self.get_lesson(request, pk, lesson_id)
        LessonProgress.objects.get_or_create(student=request.user, lesson=lesson)
        return Response({'completed': True})

    def delete(self, request, pk, lesson_id):
        lesson = self.get_lesson(request, pk, lesson_id)
        LessonProgress.objects.filter(student=request.user, lesson=lesson).delete()
        return Response({'completed': False})


class LessonQuizView(APIView):
    permission_classes = [IsStudent]

    def get(self, request, pk, lesson_id):
        lesson = get_object_or_404(
            Lesson, pk=lesson_id, course_id=pk, course__is_published=True
        )
        if not Enrollment.objects.filter(student=request.user, course_id=pk).exists():
            raise PermissionDenied("You are not enrolled in this course. Please enroll into the course first.")
        quiz = get_object_or_404(Quiz, lesson=lesson)
        return Response(QuizStudentSerializer(quiz).data)


class LessonQuizSubmitView(APIView):
    permission_classes = [IsStudent]

    def post(self, request, pk, lesson_id):
        lesson = get_object_or_404(
            Lesson, pk=lesson_id, course_id=pk, course__is_published=True
        )
        if not Enrollment.objects.filter(student=request.user, course_id=pk).exists():
            raise PermissionDenied('You are not enrolled in this course.')
        quiz = get_object_or_404(Quiz, lesson=lesson)

        answers = request.data.get('answers', {})
        if not isinstance(answers, dict):
            return Response(
                {'detail': 'answers must be an object.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        questions = quiz.questions.all()
        score = 0
        for question in questions:
            chosen = answers.get(str(question.id))
            try:
                chosen_id = int(chosen)
            except (TypeError, ValueError):
                continue  # unanswered or invalid, counts as wrong
            if question.choices.filter(id=chosen_id, is_correct=True).exists():
                score += 1

        total = questions.count()
        Attempt.objects.create(
            student=request.user, quiz=quiz, score=score, total=total
        )
        return Response({'score': score, 'total': total})


def score_answers(quiz, answers):
    """Count correct answers. answers looks like {"questionId": choiceId}."""
    questions = quiz.questions.all()
    score = 0
    for question in questions:
        chosen = answers.get(str(question.id))
        try:
            chosen_id = int(chosen)
        except (TypeError, ValueError):
            continue  # unanswered or invalid counts as wrong
        if question.choices.filter(id=chosen_id, is_correct=True).exists():
            score += 1
    return score, questions.count()


class CourseQuizMixin:
    """Finds a course's final quiz and checks the student may open it."""

    def get_quiz(self, request, pk):
        course = get_object_or_404(Course, pk=pk, is_published=True)
        if not Enrollment.objects.filter(student=request.user, course=course).exists():
            raise PermissionDenied('You are not enrolled in this course.')
        quiz = get_object_or_404(Quiz, course=course)

        total = course.lessons.count()
        done = LessonProgress.objects.filter(
            student=request.user, lesson__course=course
        ).count()
        if total == 0 or done < total:
            raise PermissionDenied('Complete all lessons to unlock the final quiz.')
        return quiz


class CourseQuizView(CourseQuizMixin, APIView):
    permission_classes = [IsStudent]

    def get(self, request, pk):
        quiz = self.get_quiz(request, pk)
        return Response(QuizStudentSerializer(quiz).data)


class CourseQuizSubmitView(CourseQuizMixin, APIView):
    permission_classes = [IsStudent]

    def post(self, request, pk):
        quiz = self.get_quiz(request, pk)
        answers = request.data.get('answers', {})
        if not isinstance(answers, dict):
            return Response(
                {'detail': 'answers must be an object.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        score, total = score_answers(quiz, answers)
        Attempt.objects.create(
            student=request.user, quiz=quiz, score=score, total=total
        )
        return Response({'score': score, 'total': total})


class MyAttemptsView(generics.ListAPIView):
    serializer_class = AttemptSerializer
    permission_classes = [IsStudent]

    def get_queryset(self):
        return (
            Attempt.objects.filter(student=self.request.user)
            .select_related('quiz__lesson__course', 'quiz__course')
            .order_by('-taken_at')
        )