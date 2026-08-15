const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api';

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
