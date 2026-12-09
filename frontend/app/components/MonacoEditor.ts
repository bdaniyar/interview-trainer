'use client';

import Editor, { loader } from '@monaco-editor/react';

// The assets are copied from the lockfile's Monaco package before dev/build.
// The coding workspaces work without a third-party CDN.
if (typeof window !== 'undefined') {
  loader.config({ paths: { vs: '/monaco/vs' } });
}

export type { OnMount } from '@monaco-editor/react';
export default Editor;
