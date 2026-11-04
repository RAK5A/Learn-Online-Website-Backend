from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Course, Enrollment, Lesson, LessonProgress, Quiz
from .permissions import IsStudent
from .serializers import (
    CourseDetailSerializer,
    CourseListSerializer,
    MyCourseSerializer,
    RegisterSerializer,
    QuizStudentSerializer,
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
            }
            for lesson in course.lessons.all()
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
        quiz = get_object_or_404(Quiz, lesson=Lesson)
        return Response(QuizStudentSerializer(quiz).data)