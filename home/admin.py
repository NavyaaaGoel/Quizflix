from django.contrib import admin
from .models import (
    Category, Question, Answer, Quiz, GivenQuizQuestions,
    QuizAttempt, Badge, UserBadge
)

class AnswerInline(admin.StackedInline):
    model = Answer
    extra = 0
    min_num = 1

@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    inlines = (AnswerInline,)
    list_display = ('short_question', 'category', 'mark', 'created_at')
    list_filter = ('category',)
    search_fields = ('question',)
    ordering = ('-created_at',)

    def short_question(self, obj):
        return (obj.question[:60] + '...') if len(obj.question) > 60 else obj.question
    short_question.short_description = 'Question'

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'total_questions', 'total_marks')
    search_fields = ('name',)
    readonly_fields = ('total_questions', 'total_marks')

@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    list_display = ('user', 'category', 'marks', 'total_marks', 'status', 'start_time')
    list_filter = ('status', 'category')
    search_fields = ('user__username', 'category__name')

@admin.register(GivenQuizQuestions)
class GivenQuizQuestionsAdmin(admin.ModelAdmin):
    list_display = ('question', 'answer', 'points', 'time_taken')
    search_fields = ('question__question',)

# Attempts & Badges
@admin.register(QuizAttempt)
class QuizAttemptAdmin(admin.ModelAdmin):
    list_display = ('user', 'quiz', 'score', 'started_at', 'finished_at', 'duration_seconds')
    list_filter = ('quiz__category', 'user')
    search_fields = ('user__username', 'quiz__category__name')

@admin.register(Badge)
class BadgeAdmin(admin.ModelAdmin):
    list_display = ('name', 'description')
    search_fields = ('name',)

@admin.register(UserBadge)
class UserBadgeAdmin(admin.ModelAdmin):
    list_display = ('user', 'badge', 'awarded_at')
    search_fields = ('user__username', 'badge__name')

