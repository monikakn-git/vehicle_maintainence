import React, { useRef, useState } from 'react';
import { ArrowUpRight, LockKeyhole, MousePointerClick } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export default function LoginView() {
  const { login, register, authenticating } = useAuth();
  const [isSignUp, setIsSignUp] = useState(false);
  const [username, setUsername] = useState('');
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [phone, setPhone] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [role, setRole] = useState('VEHICLE_OWNER');
  const [error, setError] = useState('');
  const [sceneClick, setSceneClick] = useState(null);
  const sceneClickCount = useRef(0);

  const handleSceneClick = (event) => {
    const bounds = event.currentTarget.getBoundingClientRect();
    sceneClickCount.current += 1;
    setSceneClick({
      id: sceneClickCount.current,
      x: ((event.clientX - bounds.left) / bounds.width) * 100,
      y: ((event.clientY - bounds.top) / bounds.height) * 100,
    });
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError('');

    try {
      if (isSignUp) {
        const normalizedUsername = username.trim();
        if (!/^[A-Za-z0-9._-]{3,80}$/.test(normalizedUsername)) {
          setError('Username must be 3–80 characters using letters, numbers, dots, underscores, or hyphens.');
          return;
        }
        if (password !== confirmPassword) {
          setError('Passwords do not match.');
          return;
        }
        await register({
          username: normalizedUsername,
          full_name: fullName.trim(),
          email: email.trim(),
          phone: phone.trim() || undefined,
          password,
        });
      } else {
        await login(username.trim(), password, role);
      }
    } catch (loginError) {
      setError(loginError.message || (isSignUp
        ? 'Unable to create your account. Check your details and try again.'
        : 'Unable to sign in. Check your credentials and try again.'));
    }
  };

  return (
    <main className="login-shell">
      <button
        type="button"
        className="login-scene"
        onClick={handleSceneClick}
        aria-label="Click the background photo to animate it"
        title="Click the photo to animate it"
      >
        <img className="login-vehicle-photo" src="/images/vehicle-login.jpg" alt="" />
        <span className="login-motion-trail login-motion-trail-one" aria-hidden="true" />
        <span className="login-motion-trail login-motion-trail-two" aria-hidden="true" />
        {sceneClick && (
          <span
            key={sceneClick.id}
            className="login-click-ripple"
            style={{ left: `${sceneClick.x}%`, top: `${sceneClick.y}%` }}
            aria-hidden="true"
          />
        )}
      </button>
      <div className="login-scene-shade" aria-hidden="true" />
      <span className="login-scene-hint" aria-hidden="true">
        <MousePointerClick size={15} /> Click photo
      </span>

      <section className="login-brand" aria-label="VEHIX">
        <div className="login-wordmark">
          <svg className="login-mark" viewBox="0 0 48 48" aria-hidden="true">
            <defs>
              <linearGradient id="vehix-mark-gradient" x1="5" y1="4" x2="43" y2="44" gradientUnits="userSpaceOnUse">
                <stop stopColor="#38BDF8" />
                <stop offset="1" stopColor="#0369A1" />
              </linearGradient>
            </defs>
            <path d="M24 2.5 43.5 13.25v21.5L24 45.5 4.5 34.75v-21.5L24 2.5Z" fill="url(#vehix-mark-gradient)" />
            <path d="m13 14 8.3 20h5.4L35 14h-6.2L24 26.1 19.2 14H13Z" fill="#F8FAFC" />
            <path d="m32.7 10.1 4.1 2.3" stroke="#BEF264" strokeWidth="2.5" strokeLinecap="round" />
          </svg>
          <span className="login-brand-type">
            <span className="login-brand-name">VEHIX</span>
            <span className="login-brand-tagline">FLEET INTELLIGENCE</span>
          </span>
        </div>
      </section>

      <section className="login-panel" aria-labelledby="login-title">
        <div className="login-panel-heading">
          <span className="login-lock"><LockKeyhole size={17} /></span>
          <p className="login-eyebrow">{isSignUp ? 'CREATE ACCOUNT' : 'ACCOUNT ACCESS'}</p>
        </div>
        <h2 id="login-title">{isSignUp ? 'Create your account' : 'Sign in to VEHIX'}</h2>
        <p className="login-subtitle">
          {isSignUp
            ? 'Create an account to manage your vehicle information.'
            : 'Enter your account details to continue.'}
        </p>

        <form className="login-form" onSubmit={handleSubmit}>
          {isSignUp ? (
            <>
              <label htmlFor="signup-full-name">Full name</label>
              <input
                id="signup-full-name"
                name="name"
                autoComplete="name"
                value={fullName}
                onChange={(event) => setFullName(event.target.value)}
                maxLength={150}
                required
              />
              <label htmlFor="signup-email">Email address</label>
              <input
                id="signup-email"
                name="email"
                type="email"
                autoComplete="email"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                maxLength={120}
                required
              />
            </>
          ) : (
            <>
              <label htmlFor="login-role">Role</label>
              <select
                id="login-role"
                name="role"
                className="login-role-select"
                value={role}
                onChange={(event) => setRole(event.target.value)}
                required
              >
                <option value="VEHICLE_OWNER">Vehicle owner</option>
                <option value="MECHANIC">Mechanic</option>
                <option value="ADMIN">Admin</option>
                <option value="SERVICE_MANAGER">Service manager</option>
              </select>
            </>
          )}

          <label htmlFor="login-username">{isSignUp ? 'Username' : 'Username or email'}</label>
          <input
            id="login-username"
            name="username"
            autoComplete="username"
            value={username}
            onChange={(event) => setUsername(event.target.value)}
            maxLength={80}
            required
          />

          {isSignUp && (
            <>
              <label htmlFor="signup-phone">Phone number (optional)</label>
              <input
                id="signup-phone"
                name="phone"
                type="tel"
                autoComplete="tel"
                value={phone}
                onChange={(event) => setPhone(event.target.value)}
                maxLength={20}
              />
            </>
          )}

          <label htmlFor="login-password">Password</label>
          <input
            id="login-password"
            name="password"
            type="password"
            autoComplete={isSignUp ? 'new-password' : 'current-password'}
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            minLength={isSignUp ? 8 : undefined}
            maxLength={128}
            required
          />

          {isSignUp && (
            <>
              <label htmlFor="signup-confirm-password">Confirm password</label>
              <input
                id="signup-confirm-password"
                name="confirm-password"
                type="password"
                autoComplete="new-password"
                value={confirmPassword}
                onChange={(event) => setConfirmPassword(event.target.value)}
                minLength={8}
                maxLength={128}
                required
              />
              <p className="login-signup-note">
                New accounts are for vehicle owners. Staff accounts are managed by an administrator.
              </p>
            </>
          )}

          {error && <p className="login-error" role="alert">{error}</p>}

          <button type="submit" className="login-submit" disabled={authenticating}>
            {authenticating ? (isSignUp ? 'Creating account...' : 'Signing in...') : (isSignUp ? 'Create account' : 'Sign in')}
            {!authenticating && <ArrowUpRight size={17} />}
          </button>
        </form>

        <p className="login-mode-switch">
          {isSignUp ? 'Already have an account?' : 'New to VEHIX?'}
          <button
            type="button"
            onClick={() => {
              setIsSignUp((current) => !current);
              setError('');
            }}
          >
            {isSignUp ? 'Sign in' : 'Create account'}
          </button>
        </p>
      </section>
    </main>
  );
}