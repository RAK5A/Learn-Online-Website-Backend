from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from . import views

urlpatterns = [
    path('courses/', views.CourseListView.as_view(), name='course-list'),
    path('courses/<int:pk>/', views.CourseDetailView.as_view(), name='course-detail'),
    path('auth/register/', views.RegisterView.as_view(), name='register'),
    path('auth/login/', TokenObtainPairView.as_view(), name='login'),
    path('auth/refresh/', TokenRefreshView.as_view(), name='token-refresh'),
    path('courses/<int:pk>/enroll/', views.EnrollView.as_view(), name='course-enroll'),
    path('my-courses/', views.MyCoursesView.as_view(), name='my-courses'),
    path('courses/<int:pk>/learn/', views.CourseLearnView.as_view(), name='course-learn'),
    path(
        'courses/<int:pk>/lessons/<int:lesson_id>/complete/',
        views.LessonCompleteView.as_view(),
        name='lesson-complete',
    ),
    path('courses/<int:pk>/lessons/<int:lesson_id>/quiz/', views.LessonQuizView.as_view(), name='lesson-quiz'),
    path('courses/<int:pk>/lessons/<int:lesson_id>/quiz/submit/', views.LessonQuizSubmitView.as_view(), name='lesson-quiz-submit'),
    path('courses/<int:pk>/quiz/', views.CourseQuizView.as_view(), name='course-quiz'),
    path('courses/<int:pk>/quiz/submit/', views.CourseQuizSubmitView.as_view(), name='course-quiz-submit'),
    path('my-attempts/', views.MyAttemptsView.as_view(), name='my-attempts'),
]