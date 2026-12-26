import { Checkpoints } from './Checkpoints';
import { Rag } from './Rag';
import './styles.css';

export const experiments = {
  'ai06-plain-python-rag': Rag,
  'ai09-checkpoint-persistence': Checkpoints,
};
