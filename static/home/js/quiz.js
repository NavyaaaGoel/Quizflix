function getCookie(name) {
  let cookieValue = null;
  if (document.cookie && document.cookie !== '') {
    const cookies = document.cookie.split(';');
    for (let i = 0; i < cookies.length; i++) {
      const cookie = cookies[i].trim();
      if (cookie.substring(0, name.length + 1) === (name + '=')) {
        cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
        break;
      }
    }
  }
  return cookieValue;
}
try {
  const bdiv = document.querySelector('.background_div');
  if (bdiv) bdiv.style.height = window.innerHeight + 'px';
} catch (e) {
  console.warn('background_div not found or window height error', e);
}

let answerInput = Array.from(document.getElementsByClassName('answerInput'));
let click_uid, uid;
var questionP = $('.questionP'); 
var createObj = true; 

function getAttemptUID() {
  const meta = document.getElementById('quiz-meta');
  if (meta && meta.dataset && meta.dataset.attempt) {
    return meta.dataset.attempt;
  }
  const params = new URLSearchParams(window.location.search);
  return params.get('attempt') || null;
}

async function loadAttendedQuestionData(uid) {
  if (!uid) return;
  try {
    const res = await fetch(`/loadAttendedQuestionData/${uid}/`);
    const data = await res.json();
    if (data['status'] == 200) {
      createObj = false; 
      for (const i of data['payload']) {
        const answerEl = document.getElementById(i['uid']);
        if (!answerEl) continue;
        answerEl.disabled = true;
        if (String(i['isCorrect']).toLowerCase() === 'true') {
          answerEl.parentNode.classList.add('list-group-item-success');
          answerEl.parentNode.classList.remove('list-group-item-primary');
        }
        if (i['isSelected'] == 'true') {
          answerEl.checked = true;
          if (String(i['isCorrect']).toLowerCase() === 'false') {
            answerEl.parentNode.classList.add('list-group-item-danger');
            answerEl.parentNode.classList.remove('list-group-item-primary');
            questionP.get(0).classList.add('text-danger');
          } else {
            questionP.get(0).classList.add('text-success');
          }
        }
      }
    }
  } catch (err) {
    console.error('loadAttendedQuestionData failed', err);
  }
}

function getCurrentQuestionUID() {
  try {
    const el = document.querySelector('.questionP');
    return el ? el.id : null;
  } catch (e) { return null; }
}

async function giveCorrectAnswer(array) {
  for (const answer of array) {
    if (!answer) continue;
    answer.disabled = true;
    const uid = answer.id;
    try {
      const response = await fetch(`/checkAnswer/${uid}/false/`,  {
        method: 'GET',
        headers: { 'Accept': 'application/json' }
      });
      const data = await response.json();
      if (data['is_correct'] === 'true') {
        answer.parentNode.classList.add('list-group-item-success');
        answer.parentNode.classList.remove('list-group-item-primary');
      }
    } catch (err) {
      console.error('giveCorrectAnswer error', err);
    }
  }
}

const currentQuestionUid = getCurrentQuestionUID();
const attemptUID = getAttemptUID(); 
loadAttendedQuestionData(currentQuestionUid, attemptUID);

async function loadAttendedQuestionData(uid, attempt) {
  if (!uid) return;
  let url = `/loadAttendedQuestionData/${uid}/`;
  if (attempt) url += `?attempt=${attempt}`;
  try {
    const res = await fetch(url);
    const data = await res.json();
    if (data['status'] == 200 && data['payload']) {
      createObj = false; 
      for (const i of data['payload']) {
        const answerEl = document.getElementById(i['uid']);
        if (!answerEl) continue;
        answerEl.disabled = true;
        if (String(i['isCorrect']).toLowerCase() === 'true') {
          answerEl.parentNode.classList.add('list-group-item-success');
          answerEl.parentNode.classList.remove('list-group-item-primary');
        }
        if (i['isSelected'] == 'true') {
          answerEl.checked = true;
          if (String(i['isCorrect']).toLowerCase() === 'false') {
            answerEl.parentNode.classList.add('list-group-item-danger');
            answerEl.parentNode.classList.remove('list-group-item-primary');
            questionP.get(0).classList.add('text-danger');
          } else {
            questionP.get(0).classList.add('text-success');
          }
        }
      }
    }
  } catch (err) {
    console.error('loadAttendedQuestionData failed', err);
  }
}

answerInput.forEach((inputEl) => {
  inputEl.addEventListener('click', async (ev) => {
    const answerUid = ev.target.id;
    const attemptUID = getAttemptUID();
    const createObjStr = String(createObj);
    try {
      const response = await fetch(`/checkAnswer/${answerUid}/${createObjStr}/`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': getCookie('csrftoken')
        },
        body: JSON.stringify({ attempt: attemptUID })
      });
      const data = await response.json();

      if (data['status'] == 200) {
        if (data['is_correct'] == 'true') {
          ev.target.parentNode.classList.add('list-group-item-success');
          questionP.addClass('text-success');
          giveAlert('alertDiv', 'success', "That's right!");
          if (data['marks'] !== undefined) {
            const marksEl = document.getElementById('marks');
            if (marksEl) marksEl.innerHTML = data['marks'];
          }
        } else {
          ev.target.parentNode.classList.add('list-group-item-danger');
          questionP.addClass('text-danger');
          giveAlert('alertDiv', 'danger', 'Sorry! Wrong answer');
        }

        answerInput = Array.from(document.getElementsByClassName('answerInput'));

        giveCorrectAnswer(answerInput);
        ev.target.parentNode.classList.remove('list-group-item-primary');

      } else {
        giveAlert('alertDiv', 'danger', "Very Smart! Don't Try To Manipulate");
      }
    } catch (err) {
      console.error('checkAnswer POST failed', err);
      giveAlert('alertDiv', 'danger', 'Network Error');
    }
  });
});

document.addEventListener('DOMContentLoaded', function() {
  function getQueryVar(name) {
    const params = new URLSearchParams(window.location.search);
    return params.get(name);
  }

  const attemptUID = getAttemptUID() || getQueryVar('attempt');
  const totalMinutes = parseFloat(document.body.dataset.quizTotalMinutes || '0');
  const timeEl = document.getElementById('quizTimer');

  if (!attemptUID || !totalMinutes || totalMinutes <= 0) {
    return;
  }
  let remaining = Math.floor(totalMinutes * 60); 

  function renderTimer() {
    if (timeEl) {
      const mins = Math.floor(remaining / 60);
      const secs = remaining % 60;
      timeEl.textContent = `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;
    }
  }
  renderTimer();

  const interval = setInterval(() => {
    remaining -= 1;
    renderTimer();
    if (remaining <= 0) {
      clearInterval(interval);
      autoSubmit();
    }
  }, 1000);

  function collectAnswers() {
    const payload = {};
    const qUid = getCurrentQuestionUID();
    if (qUid) {
      const checked = document.querySelector('.answerInput:checked');
      if (checked) {
        const label = document.querySelector(`label[for="${checked.id}"]`);
        payload[qUid] = {
          answer_uid: checked.id,
          answer_text: label ? label.textContent.trim() : ''
        };
      }
    } else {
      document.querySelectorAll('.answerInput:checked').forEach((inp) => {
        const qElem = inp.closest('form') || inp.closest('.question-block') || document.querySelector('.questionP');
        const qId = qElem ? (qElem.querySelector('.questionP') ? qElem.querySelector('.questionP').id : null) : null;
        if (qId) {
          const label = document.querySelector(`label[for="${inp.id}"]`);
          payload[qId] = { answer_uid: inp.id, answer_text: label ? label.textContent.trim() : '' };
        }
      });
    }
    return payload;
  }

  function autoSubmit() {
    const answers = collectAnswers();
    fetch(`/finish-attempt/${attemptUID}/`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-CSRFToken': getCookie('csrftoken')
      },
      body: JSON.stringify({ answers })
    })
      .then(r => r.json().catch(() => ({})))
      .then(data => {
        window.location.href = '/attempts/';
      })
      .catch(err => {
        console.error('autoSubmit error', err);
        window.location.href = '/attempts/';
      });
  }
});

async function finishAttemptNow() {
  const attempt = getAttemptUID();
  if (!attempt) {
    window.location.href = '/attempts/';
    return;
  }
  const answers = collectAnswers(); 
  try {
    const res = await fetch(`/finish-attempt/${attempt}/`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-CSRFToken': getCookie('csrftoken')
      },
      body: JSON.stringify({ answers })
    });
    const data = await res.json().catch(()=>({}));
    window.location.href = '/attempts/';
  } catch (err) {
    console.error('finishAttempt error', err);
    window.location.href = '/attempts/';
  }
}

document.addEventListener('DOMContentLoaded', function () {
    const finishBtn = document.getElementById('finishAttemptBtn');
    if (finishBtn) {
        finishBtn.addEventListener('click', function (e) {
            e.preventDefault();
            const attemptUid = this.dataset.attempt;

            fetch(`/finish-attempt/${attemptUid}/`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': getCSRFToken(),
                },
                body: JSON.stringify({})
            })
            .then(() => {
                window.location.href = "/";
            })
            .catch(err => {
                console.error('Error finishing quiz:', err);
                window.location.href = "/";
            });
        });
    }

    function getCSRFToken() {
        const name = 'csrftoken';
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const c = cookies[i].trim();
            if (c.startsWith(name + '=')) {
                return c.substring(name.length + 1, c.length);
            }
        }
        return '';
    }
});