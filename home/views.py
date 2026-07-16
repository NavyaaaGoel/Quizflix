import json
import traceback
from typing import Optional
from django.shortcuts import render, HttpResponse, redirect, get_object_or_404
from django.http import JsonResponse
from django.utils import timezone
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Max, Value, Count, Q
from django.db.models.functions import Coalesce
from django.contrib import messages
from django.contrib.auth import login, logout, authenticate, get_user_model
from django.contrib.auth.decorators import login_required
from .models import (Category, Question, Answer, Quiz, GivenQuizQuestions, QuizAttempt, Badge, UserBadge,)
from django.contrib.auth import get_user_model
User = get_user_model()
@login_required
def index(request):
    categories = Category.objects.all()
    context = {'categories': categories, 'homeactive': True}

    if request.user.is_authenticated:
        user_badges = request.user.user_badges.select_related('badge').all()
        context['user_badges'] = user_badges
    category_text = request.GET.get('category')
    if category_text:
        user = request.user
        quiz_query = Quiz.objects.filter(
            Q(user=user) & Q(category__name=category_text)
        )
        if not quiz_query.exists():
            category = Category.objects.get(name=category_text)
            quiz = Quiz.objects.create(
                user=user, total_marks=0, category=category, marks=0)
            quiz.save()
        else:
            quiz = quiz_query.first()
        return redirect(f'quiz/?category={category_text}')
    return render(request, 'home/index.html', context)

@login_required
def check_answer(request, uid, createObj):
    try:
        payload = {'status': 200, 'detail': 'ok'}
        try:
            answer = Answer.objects.get(uid=str(uid))
        except Answer.DoesNotExist:
            return JsonResponse({'status': 400, 'detail': 'answer not found'})
        attempt_uid = None
        if request.method == "POST":
            try:
                body = request.body.decode() or ""
                if body:
                    data = json.loads(body)
                    attempt_uid = data.get("attempt") or data.get("attempt_uid")
            except Exception:
                attempt_uid = request.POST.get('attempt') or request.GET.get('attempt')
        else:
            attempt_uid = request.GET.get('attempt') or request.POST.get('attempt')

        quiz = Quiz.objects.filter(user=request.user, category=answer.question.category).order_by('-created_at').first()
        if not quiz:
            quiz = Quiz.objects.create(
                user=request.user,
                category=answer.question.category,
                total_marks=answer.question.category.total_marks or 0,
                marks=0
            )
        if str(createObj).lower() == 'true':
            question_obj, created = GivenQuizQuestions.objects.get_or_create(
                question=answer.question, answer=answer
            )
            is_already_given = quiz.given_question.filter(question=question_obj.question).exists()
            if not is_already_given:
                quiz.given_question.add(question_obj)
                quiz.save()
                payload['detail'] = 'question recorded'
            else:
                payload['detail'] = 'question already recorded'
            payload['marks'] = getattr(quiz, 'marks', 0)
        else:
            payload['detail'] = 'checked (no create)'
        payload['is_correct'] = 'true' if answer.is_correct else 'false'

        if attempt_uid:
            try:
                attempt = get_object_or_404(QuizAttempt, uid=attempt_uid, user=request.user)
                answers = attempt.answers or {}
                q_uid = str(answer.question.uid)
                answers[q_uid] = {
                    'answer_uid': str(answer.uid),
                    'answer_text': answer.answer,
                    'is_correct': answer.is_correct
                }
                with transaction.atomic():
                    attempt.answers = answers
                    new_score = 0
                    for qid, ainfo in (answers or {}).items():
                        if ainfo.get('is_correct'):
                            try:
                                q = Question.objects.get(uid=qid)
                                new_score += q.mark
                            except Question.DoesNotExist:
                                pass
                    attempt.score = new_score
                    attempt.save()
                payload['attempt_score'] = attempt.score
            except Exception as ex:
                payload['attempt_score'] = None
                payload['detail'] = f'attempt update failed: {str(ex)}'
        return JsonResponse(payload)
    except Exception:
        traceback.print_exc()
        return JsonResponse({'status': 500, 'detail': 'internal server error'})

def quiz(request):
    try:
        questions = Question.objects.all()
        category = request.GET.get('category')
        attempt_uid = request.GET.get('attempt')
        quiz = None
        attempt = None
        if category:
            if attempt_uid:
                attempt = get_object_or_404(QuizAttempt, uid=attempt_uid, user=request.user)
                quiz = attempt.quiz
            else:
                quiz = Quiz.objects.filter(user=request.user, category__name=category).order_by('-created_at').first()
                if not quiz:
                    category_obj = get_object_or_404(Category, name=category)
                    quiz = Quiz.objects.create(
                        user=request.user,
                        category=category_obj,
                        total_marks=category_obj.total_marks or 0,
                        marks=0
                    )
            try:
                quiz.calculateMarks()
            except Exception:
                pass

            try:
                quiz.category.get_total()
            except Exception:
                pass
            quiz.save()
            quiz.category.save()

            questions = questions.filter(category__name__icontains=category)
        else:
            quiz = None
        p = Paginator(questions, 1)
        page_no = request.GET.get('page') or 1
        try:
            page_obj = p.get_page(page_no)
        except:
            page_obj = p.get_page(1)

        context = {
            'page_obj': page_obj,
            'category': category,
            'quiz': quiz,
            'attempt': attempt,      
            'homeactive': True
        }
        return render(request, 'home/quiz.html', context)
    except Exception as e:
        return HttpResponse("Something Went Wrong --->")

def sign_up(request):

    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password1']
        if not User.objects.filter(username=username).exists():
            user = User.objects.create_user(
                username=username, password=password)
            user.save()
            messages.success(request, 'Signed Up successfully.')
            return redirect('sign_in')
        messages.error(
            request, 'User already exist try with different username.')
    return render(request, 'home/signup.html', {'sign_up_active': True})

def sign_in(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if (user):
            login(request, user)
            messages.success(request, 'Signed In Successfully.')
            return redirect('index')
        messages.error(request, 'Enter valid username or password.')
    return render(request, 'home/signin.html', {'sign_in_active': True})

def sign_out(request):
    logout(request)
    return redirect('/')

def loadAttendedQuestionData(request, uid):
    try:
        attempt_uid = request.GET.get('attempt') or request.POST.get('attempt') or None
        payload = []
        status = 404

        if attempt_uid:
            try:
                attempt = get_object_or_404(QuizAttempt, uid=attempt_uid, user=request.user)
                answers = attempt.answers or {}
                qinfo = answers.get(str(uid))
                if qinfo:
                    status = 200
                    answer_uid = qinfo.get('answer_uid') or qinfo.get('answer') or None
                    if answer_uid:
                        try:
                            ans_obj = Answer.objects.get(uid=answer_uid)
                            question_obj = ans_obj.question
                            for a in question_obj.answers.all():
                                payload.append({
                                    'uid': str(a.uid),
                                    'isCorrect': str(a.is_correct),
                                    'isSelected': 'true' if str(a.uid) == str(ans_obj.uid) else 'false'
                                })
                        except Answer.DoesNotExist:
                            payload.append({
                                'uid': str(answer_uid),
                                'isCorrect': str(qinfo.get('is_correct', False)),
                                'isSelected': 'true'
                            })
                    else:
                        payload = []
                else:
                    status = 404
            except Exception:
                status = 404

            return JsonResponse({'status': status, 'payload': payload})
        try:
            givenQuiz = Quiz.objects.filter(
                Q(user=request.user) & Q(given_question__question__uid=uid)
            ).order_by('-created_at')
            if givenQuiz.exists():
                quiz = givenQuiz.first()
                all_given_questions = quiz.given_question.filter(question__uid=uid)
                if all_given_questions.exists():
                    status = 200
                    given_answer = all_given_questions.first().answer
                    for i in all_given_questions.first().question.answers.all():
                        payload.append({
                            'uid': str(i.uid),
                            'isCorrect': str(i.is_correct),
                            'isSelected': 'true' if i == given_answer else 'false'
                        })
        except Exception:
            status = 404
        return JsonResponse({'status': status, 'payload': payload})
    except Exception:
        return JsonResponse({'status': 404, 'payload': []})

@login_required
def start_quiz(request, category_name):
    category = get_object_or_404(Category, name=category_name)
    user = request.user
    quiz = Quiz.objects.create(user=user, category=category, total_marks=category.total_marks or 0, marks=0)
    attempt = QuizAttempt.objects.create(user=user, quiz=quiz, score=0, answers={})
    return redirect(f'/quiz/?category={category_name}&attempt={attempt.uid}')

@login_required
def attempts_list(request):
    attempts = QuizAttempt.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'home/attempts_list.html', {'attempts': attempts})

@login_required
def attempt_detail(request, uid):
    attempt = get_object_or_404(QuizAttempt, uid=uid, user=request.user)
    
    detailed_answers = []
    if attempt.answers:
        for q_uid, a_val in attempt.answers.items():
            try:
                q = Question.objects.get(uid=q_uid)
                question_text = q.question
            except Question.DoesNotExist:
                question_text = "Unknown Question"

            answer_text = ""
            if isinstance(a_val, dict):
                answer_text = a_val.get("answer_text") or a_val.get("answer") or str(a_val)
            else:
                answer_text = str(a_val)

            detailed_answers.append({
                "question": question_text,
                "answer": answer_text
            })
    
    return render(request, 'home/attempt_detail.html', {
        'attempt': attempt,
        'detailed_answers': detailed_answers
    })


def leaderboard(request):
    from django.contrib.auth import get_user_model
    User = get_user_model()
    top_users = User.objects.annotate(best=Coalesce(Max('attempts__score'), Value(0))).order_by('-best')[:20]

    category_tops = {}
    for cat in Category.objects.all():
        category_tops[cat] = QuizAttempt.objects.filter(quiz__category=cat).order_by('-score')[:3]
    return render(request, 'home/leaderboard.html', {'top_users': top_users, 'category_tops': category_tops})

@login_required
def badges(request):
    all_badges = Badge.objects.all().order_by('name')
    user_badge_ids = set()
    if request.user.is_authenticated:
        user_badge_ids = set(
            UserBadge.objects.filter(user=request.user).values_list('badge_id', flat=True)
        )
    badges_list = []
    for b in all_badges:
        badges_list.append({
            'badge': b,
            'owned': (b.id in user_badge_ids)
        })
    context = {
        'badges_list': badges_list,
        'homeactive': False,
    }
    return render(request, 'home/badges.html', context)

@login_required
def finish_quiz(request, attempt_uid):
    import json
    from django.db import transaction
    attempt = get_object_or_404(QuizAttempt, uid=attempt_uid, user=request.user)
    quiz = attempt.quiz
    answers_payload = {}
    if request.method == 'POST' and request.body:
        try:
            payload = json.loads(request.body.decode('utf-8') or '{}')
            answers_payload = payload.get('answers', {}) or {}
        except Exception:
            answers_payload = {}
    if answers_payload:
        attempt.answers = answers_payload
    try:
        quiz.category.get_total()  
        quiz.category.save()
    except Exception:
        pass
    try:
        quiz.calculateMarks()
        quiz.save()
    except Exception:
        pass
    score = 0
    try:
        for q_uid, ainfo in (attempt.answers or {}).items():
            if isinstance(ainfo, dict):
                is_correct_flag = ainfo.get('is_correct')
                if is_correct_flag is True or str(is_correct_flag).lower() == 'true':
                    try:
                        q = Question.objects.get(uid=q_uid)
                        score += q.mark
                    except Question.DoesNotExist:
                        pass
                else:
                    ans_uid = ainfo.get('answer_uid') or ainfo.get('answer')
                    if ans_uid:
                        try:
                            ans = Answer.objects.get(uid=ans_uid)
                            if ans.is_correct:
                                score += ans.question.mark
                        except Answer.DoesNotExist:
                            pass
            else:
                pass
    except Exception:
        try:
            quiz.calculateMarks()
            score = quiz.marks
        except Exception:
            score = getattr(attempt, 'score', 0)
    attempt.score = score
    attempt.finished_at = attempt.finished_at or timezone.now()
    attempt.duration_seconds = attempt.duration_seconds or int((attempt.finished_at - attempt.started_at).total_seconds())
    attempt.save()
    try:
        quiz.given_question.clear()
        quiz.marks = 0
        quiz.save()
    except Exception:
        pass

    try:
        total = quiz.category.total_marks or quiz.total_marks or 0
        percent = (attempt.score / total * 100) if total > 0 else 0
    except Exception:
        percent = 0

    if percent >= 80:
        badge, _ = Badge.objects.get_or_create(
            name='Scored 80%+',
            defaults={'description': 'Scored 80% or higher in a quiz'}
        )
        UserBadge.objects.get_or_create(user=request.user, badge=badge)
    completed_count = QuizAttempt.objects.filter(user=request.user, finished_at__isnull=False).count()
    if completed_count == 1:
        badge, _ = Badge.objects.get_or_create(
            name='First Quiz Completed',   # match the badge name you use in admin
            defaults={'description': 'Completed first quiz attempt'}
        )
        UserBadge.objects.get_or_create(user=request.user, badge=badge)
    if total > 0 and attempt.score == total:
        badge, _ = Badge.objects.get_or_create(
            name='Perfect Score!',
            defaults={'description': 'Achieved perfect score in a quiz'}
        )
        UserBadge.objects.get_or_create(user=request.user, badge=badge)
    is_ajax = request.headers.get('x-requested-with') == 'XMLHttpRequest'
    if is_ajax or request.method == 'POST':
        return JsonResponse({'status': 'ok', 'score': attempt.score})
    return redirect('attempts_list')