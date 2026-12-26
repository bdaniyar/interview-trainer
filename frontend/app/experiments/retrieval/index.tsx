import { Chunks } from './Chunks';
import { Direction } from './Direction';
import { Fusion } from './Fusion';
import { ContextWindow } from './Window';
import './styles.css';

export const experiments = {
  'ai02-context-window-budget': ContextWindow,
  'ai06-cosine-similarity': Direction,
  'ai06-chunking-and-provenance': Chunks,
  'ai06-hybrid-and-rerank': Fusion,
};
