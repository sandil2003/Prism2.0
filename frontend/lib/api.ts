const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

export interface UserRegistrationData {
  name: string;
  email: string;
  password: string;
  affiliation?: string;
  primary_field?: string;
  newsletter_subscribed?: boolean;
}

export interface UserLoginData {
  email: string;
  password: string;
}

export interface AuthResponse {
  user: {
    id: string;
    name?: string;
    email: string;
    affiliation?: string;
    primary_field?: string;
    newsletter_subscribed: boolean;
    created_at: string;
  };
  access_token: string;
  token_type: string;
}

export async function registerUser(data: UserRegistrationData): Promise<AuthResponse> {
  const res = await fetch(`${API_BASE_URL}/auth/signup`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(data),
  });

  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to create account. Please try again.');
  }

  const authData: AuthResponse = await res.json();
  if (typeof window !== 'undefined') {
    localStorage.setItem('prism_auth_token', authData.access_token);
    localStorage.setItem('prism_user', JSON.stringify(authData.user));
  }
  return authData;
}

export async function loginUser(data: UserLoginData): Promise<AuthResponse> {
  const res = await fetch(`${API_BASE_URL}/auth/login`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(data),
  });

  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Invalid email or password.');
  }

  const authData: AuthResponse = await res.json();
  if (typeof window !== 'undefined') {
    localStorage.setItem('prism_auth_token', authData.access_token);
    localStorage.setItem('prism_user', JSON.stringify(authData.user));
  }
  return authData;
}

export async function fetchPapers() {
  try {
    const res = await fetch(`${API_BASE_URL}/papers`);
    if (!res.ok) throw new Error('Failed to fetch papers');
    return await res.json();
  } catch (error) {
    console.error(error);
    // Fallback mock data
    return [
      { id: '1', title: 'Attention Is All You Need', abstract: 'The dominant sequence transduction models...', tags: ['NLP', 'Transformers'] },
    ];
  }
}

export async function fetchPaperById(id: string) {
  try {
    const res = await fetch(`${API_BASE_URL}/papers/${id}`);
    if (!res.ok) throw new Error('Failed to fetch paper');
    return await res.json();
  } catch (error) {
    console.error(error);
    // Fallback mock data
    return {
      id,
      title: 'Attention Is All You Need',
      authors: ['Ashish Vaswani', 'Noam Shazeer'],
      abstract: 'The dominant sequence transduction models...',
      sections: []
    };
  }
}

export async function fetchStats() {
    try {
        const res = await fetch(`${API_BASE_URL}/stats`);
        if (!res.ok) throw new Error('Failed to fetch stats');
        return await res.json();
    } catch (error) {
        console.error(error);
        return {
            papersAnalyzed: 1204,
            insightsGen: 8432,
            hoursSaved: 340.5
        }
    }
}
