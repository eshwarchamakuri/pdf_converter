import { useState } from 'react';
import axios from 'axios';
import { AlertCircle, CheckCircle2, Mail, Send } from 'lucide-react';

export default function ContactPage() {
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [message, setMessage] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [statusMessage, setStatusMessage] = useState('');
  const [errorMessage, setErrorMessage] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    setStatusMessage('');
    setErrorMessage('');

    if (name.trim().length < 2) {
      setErrorMessage('Please enter your name (at least 2 characters).');
      return;
    }
    if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email.trim())) {
      setErrorMessage('Please enter a valid email address.');
      return;
    }
    if (message.trim().length < 5) {
      setErrorMessage('Please enter a message (at least 5 characters).');
      return;
    }

    setSubmitting(true);
    try {
      const res = await axios.post('/api/contact', {
        name: name.trim(),
        email: email.trim(),
        message: message.trim(),
      });
      setStatusMessage(
        res.data?.message || 'Thank you for contacting us! Your message has been sent.'
      );
      setName('');
      setEmail('');
      setMessage('');
    } catch (err) {
      const serverMsg = err.response?.data?.error;
      setErrorMessage(serverMsg || 'Unable to submit your message right now. Please try again.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div>
      <section className="page-header-banner">
        <div className="container">
          <h1>Contact Us</h1>
          <p>
            Have feedback, questions, or suggestions about PDF Converter? Send us a message below.
          </p>
        </div>
      </section>

      <section className="section">
        <div className="container" style={{ maxWidth: '640px' }}>
          <div className="content-card">
            <div style={{ display: 'flex', alignItems: 'center', gap: '12px', marginBottom: '20px' }}>
              <div className="tool-icon-box" style={{ width: 44, height: 44 }}>
                <Mail size={21} />
              </div>
              <div>
                <h2 style={{ margin: 0, fontSize: '1.25rem' }}>Send a Message</h2>
                <p style={{ margin: 0, fontSize: '0.88rem', color: 'var(--text-muted)' }}>
                  We appreciate your feedback on this B.Tech mini project.
                </p>
              </div>
            </div>

            <form onSubmit={handleSubmit} noValidate>
              <div className="form-group">
                <label className="form-label" htmlFor="contact-name">
                  Name
                </label>
                <input
                  id="contact-name"
                  type="text"
                  className="input-field"
                  placeholder="Enter your full name"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  disabled={submitting}
                  required
                />
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="contact-email">
                  Email
                </label>
                <input
                  id="contact-email"
                  type="email"
                  className="input-field"
                  placeholder="you@example.com"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  disabled={submitting}
                  required
                />
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="contact-message">
                  Message
                </label>
                <textarea
                  id="contact-message"
                  rows={5}
                  className="input-field"
                  placeholder="Write your message here..."
                  value={message}
                  onChange={(e) => setMessage(e.target.value)}
                  disabled={submitting}
                  required
                  style={{ resize: 'vertical' }}
                />
              </div>

              <button type="submit" className="btn btn-primary btn-lg" disabled={submitting}>
                <Send size={17} />
                {submitting ? 'Sending...' : 'Submit Message'}
              </button>
            </form>

            {statusMessage && (
              <div className="alert alert-success" role="status">
                <CheckCircle2 size={20} style={{ flexShrink: 0 }} />
                <span>{statusMessage}</span>
              </div>
            )}

            {errorMessage && (
              <div className="alert alert-error" role="alert">
                <AlertCircle size={20} style={{ flexShrink: 0 }} />
                <span>{errorMessage}</span>
              </div>
            )}
          </div>
        </div>
      </section>
    </div>
  );
}
