const form = document.getElementById('form')
const nameInput = document.getElementById('first_name')
const dateInput = document.getElementById('reservation_date')
const slotSelect = document.getElementById('reservation_slot')
const bookingsBox = document.getElementById('bookings')
const messageBox = document.getElementById('message')
const button = document.getElementById('button')

function showMessage(text, isError = false) {
  messageBox.textContent = text
  messageBox.classList.toggle('error', isError)
}

function showBookings(bookings) {
  const reserved = new Set(bookings.map(booking => String(booking.reservation_slot)))
  for (const option of slotSelect.options) {
    option.disabled = option.value === '' || reserved.has(option.value)
  }
  if (slotSelect.selectedOptions[0]?.disabled) slotSelect.value = ''

  const lines = bookings.map(booking => `${booking.first_name} - ${booking.reservation_time}`)
  bookingsBox.replaceChildren(...(lines.length ? lines : ['No bookings']).map(line => {
    const paragraph = document.createElement('p')
    paragraph.textContent = line
    return paragraph
  }))
}

async function loadBookings() {
  const date = dateInput.value
  document.getElementById('today').textContent = date
  if (!date) return showBookings([])
  try {
    const response = await fetch(`${form.dataset.url}?date=${date}`)
    if (!response.ok) throw new Error(response.status)
    const bookings = await response.json()
    // A slower answer for a previously selected date must not replace the current one.
    if (date === dateInput.value) showBookings(bookings)
  } catch {
    showMessage('Could not load bookings. Please try again.', true)
  }
}

dateInput.addEventListener('change', () => {
  showMessage('')
  loadBookings()
})

form.addEventListener('submit', async event => {
  event.preventDefault()
  button.disabled = true
  try {
    const response = await fetch(form.dataset.url, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-CSRFToken': form.elements.csrfmiddlewaretoken.value,
      },
      body: JSON.stringify({
        first_name: nameInput.value,
        reservation_date: dateInput.value,
        reservation_slot: slotSelect.value,
      }),
    })
    const data = await response.json()
    if (response.ok) {
      showMessage(`Booked: ${data.reservation_date}, ${data.reservation_time}.`)
      nameInput.value = ''
      slotSelect.value = ''
    } else {
      showMessage(Object.values(data).flat().join(' '), true)
    }
    await loadBookings()
  } catch {
    showMessage('Could not save the booking. Please try again.', true)
  } finally {
    button.disabled = false
  }
})

loadBookings()
