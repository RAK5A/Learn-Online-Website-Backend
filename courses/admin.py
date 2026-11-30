from django.contrib import admin
from django.db.models import Q

from .models import (
    Attempt, Choice, Course, Enrollment, Lesson,
    LessonProgress, Question, Quiz,
)


class TeacherScopedAdmin(admin.ModelAdmin):
    """Superusers see everything. Teachers only see rows that belong to their courses."""

    # Paths from this model to the teacher who owns it
    owner_lookups = []
    # Field name on this model -> paths from the related model to its teacher
    scoped_foreign_keys = {}

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        if not self.owner_lookups:
            return qs.none()
        query = Q()
        for lookup in self.owner_lookups:
            query |= Q(**{lookup: request.user})
        return qs.filter(query).distinct()

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        lookups = self.scoped_foreign_keys.get(db_field.name)
        if lookups and not request.user.is_superuser:
            query = Q()
            for lookup in lookups:
                query |= Q(**{lookup: request.user})
            related_model = db_field.remote_field.model
            kwargs['queryset'] = related_model.objects.filter(query).distinct()
        return super().formfield_for_foreignkey(db_field, request, **kwargs)


class LessonInline(admin.StackedInline):
    model = Lesson
    extra = 1


class EnrollmentInline(admin.TabularInline):
    model = Enrollment
    extra = 0
    can_delete = False
    fields = ('student', 'enrolled_at')
    readonly_fields = ('student', 'enrolled_at')
    verbose_name_plural = 'Enrolled students'

    def has_add_permission(self, request, obj=None):
        return False


class CourseAdmin(TeacherScopedAdmin):
    owner_lookups = ['teacher']
    list_display = ('title', 'teacher', 'is_published')
    inlines = [LessonInline, EnrollmentInline]

    def get_readonly_fields(self, request, obj=None):
        if request.user.is_superuser:
            return super().get_readonly_fields(request, obj)
        return ('teacher',)

    def save_model(self, request, obj, form, change):
        if not change and not request.user.is_superuser:
            obj.teacher = request.user
        super().save_model(request, obj, form, change)


class LessonAdmin(TeacherScopedAdmin):
    owner_lookups = ['course__teacher']
    scoped_foreign_keys = {'course': ['teacher']}
    list_display = ('title', 'course', 'order')


class QuizAdmin(TeacherScopedAdmin):
    owner_lookups = ['lesson__course__teacher', 'course__teacher']
    scoped_foreign_keys = {
        'lesson': ['course__teacher'],
        'course': ['teacher'],
    }
    list_display = ('title', 'lesson', 'course')


class ChoiceInline(admin.TabularInline):
    model = Choice
    extra = 3


class QuestionAdmin(TeacherScopedAdmin):
    owner_lookups = ['quiz__lesson__course__teacher', 'quiz__course__teacher']
    scoped_foreign_keys = {
        'quiz': ['lesson__course__teacher', 'course__teacher'],
    }
    list_display = ('text', 'quiz')
    inlines = [ChoiceInline]


class EnrollmentAdmin(TeacherScopedAdmin):
    owner_lookups = ['course__teacher']
    list_display = ('student', 'course', 'enrolled_at')


class LessonProgressAdmin(TeacherScopedAdmin):
    owner_lookups = ['lesson__course__teacher']
    list_display = ('student', 'lesson', 'completed_at')


class AttemptAdmin(TeacherScopedAdmin):
    owner_lookups = ['quiz__lesson__course__teacher', 'quiz__course__teacher']
    list_display = ('student', 'quiz', 'score', 'total', 'taken_at')


admin.site.register(Course, CourseAdmin)
admin.site.register(Lesson, LessonAdmin)
admin.site.register(Quiz, QuizAdmin)
admin.site.register(Question, QuestionAdmin)
admin.site.register(Enrollment, EnrollmentAdmin)
admin.site.register(LessonProgress, LessonProgressAdmin)
admin.site.register(Attempt, AttemptAdmin)