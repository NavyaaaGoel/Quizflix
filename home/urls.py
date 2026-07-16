from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name="index"),
    path('checkAnswer/<uid>/<str:createObj>/', views.check_answer, name='check_answer'),
    path('quiz/', views.quiz, name="quiz"),
    path('signUp/', views.sign_up, name='sign_up'),
    path('signIn/', views.sign_in, name='sign_in'),
    path('signOut/', views.sign_out, name='sign_out'),
    path('loadAttendedQuestionData/<uid>/', views.loadAttendedQuestionData, name='load_attended_question_data'),
    path('start_quiz/<str:category_name>/', views.start_quiz, name='start_quiz'),
    path('finish-attempt/<uuid:attempt_uid>/', views.finish_quiz, name='finish_quiz'),
    path('attempts/', views.attempts_list, name='attempts_list'),
    path('attempt/<uuid:uid>/', views.attempt_detail, name='attempt_detail'),
    path('leaderboard/', views.leaderboard, name='leaderboard'),
    path('badges/', views.badges, name='badges'),
    path('start/<str:category_name>/', views.start_quiz, name='start_quiz')
]

