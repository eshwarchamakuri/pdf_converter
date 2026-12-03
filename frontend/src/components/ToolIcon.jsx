import {
  Combine,
  FileText,
  FileType2,
  Image,
  ImagePlus,
  Images,
  Info,
  Lock,
  Minimize2,
  RotateCw,
  Scissors,
  Table2,
  Trash2,
} from 'lucide-react';

const ICONS = {
  FileText,
  FileType2,
  ImagePlus,
  Image,
  Images,
  Table2,
  Combine,
  Scissors,
  Minimize2,
  RotateCw,
  Trash2,
  Lock,
  Info,
};

export default function ToolIcon({ name, size = 22 }) {
  const IconComponent = ICONS[name] || FileText;
  return <IconComponent size={size} strokeWidth={2} />;
}
