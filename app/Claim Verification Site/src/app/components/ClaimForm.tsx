import { useState } from 'react';

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from './ui/card';
import { Input } from './ui/input';
import { Label } from './ui/label';
import { Textarea } from './ui/textarea';
import { Button } from './ui/button';
import { Upload, X, CheckCircle2, XCircle, AlertTriangle, Brain, Eye, ShieldCheck, Car, IndianRupee, Percent, User, CreditCard, FileWarning, ScanLine } from 'lucide-react';
import { toast } from 'sonner';

interface ClaimResult {
  customer_name: string;
  vehicle_registration_no: string;
  detected_plate_text: string;
  plate_verified: boolean;
  plate_match_score: number;
  insurance_type: string;
  policy_valid: boolean;
  name_verified: boolean;
  name_match_score: number;
  policy_holder_name: string;
  vit_labels: string[];
  cross_match_score: number;
  claim_type: string;
  repair_estimate: number;
  idv: number;
  deductible: number;
  zero_dep_addon: boolean;
  depreciation_applied: number;
  idv_approved_amount: number;
  idv_assessment: string;
  estimate_fair_range: string;
  estimate_inflated: boolean;
  estimate_warning: string;
  decision: string;
  reasoning: string;
  final_response: string;
}

export function ClaimForm() {
  const [userName, setUserName] = useState('');
  const [registrationNo, setRegistrationNo] = useState('');
  const [description, setDescription] = useState('');
  const [claimType, setClaimType] = useState('partial_damage');
  const [repairEstimate, setRepairEstimate] = useState('');
  const [photos, setPhotos] = useState<File[]>([]);
  const [photoPreviews, setPhotoPreviews] = useState<string[]>([]);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [result, setResult] = useState<ClaimResult | null>(null);
  const [processingStage, setProcessingStage] = useState('');

  const handlePhotoUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = Array.from(e.target.files || []);
    if (files.length + photos.length > 5) {
      toast.error('Maximum 5 photos allowed');
      return;
    }
    setPhotos([...photos, ...files]);
    files.forEach(file => {
      const reader = new FileReader();
      reader.onloadend = () => {
        setPhotoPreviews(prev => [...prev, reader.result as string]);
      };
      reader.readAsDataURL(file);
    });
  };

  const removePhoto = (index: number) => {
    setPhotos(photos.filter((_, i) => i !== index));
    setPhotoPreviews(photoPreviews.filter((_, i) => i !== index));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    if (!userName || !registrationNo || !description) {
      toast.error('Please fill in all required fields');
      return;
    }
    if (photos.length === 0) {
      toast.error('Please upload at least one damage photo');
      return;
    }

    setIsSubmitting(true);
    setResult(null);

    const stages = [
      '🔍 Analyzing structural damage with AI Vision...',
      '🧠 Cross-referencing claim context with AI Models...',
      '📋 Validating policy & registration against database...',
      '💰 Running Insured Declared Value (IDV) Evaluation...',
      '⚖️ Compiling final AI Verdict & Decision...',
    ];
    let stageIdx = 0;
    setProcessingStage(stages[0]);
    const interval = setInterval(() => {
      stageIdx++;
      if (stageIdx < stages.length) setProcessingStage(stages[stageIdx]);
    }, 2000);

    try {
      const formData = new FormData();
      formData.append('customer_name', userName);
      formData.append('vehicle_registration_no', registrationNo);
      formData.append('damage_description', description);
      formData.append('claim_type', claimType);
      formData.append('repair_estimate', repairEstimate || '0');
      formData.append('vehicle_photo', photos[0]);

      const response = await fetch('/submit-claim', {
        method: 'POST',
        body: formData,
      });

      clearInterval(interval);
      if (!response.ok) throw new Error('Server error');

      const data: ClaimResult = await response.json();
      setResult(data);

      if (data.decision === 'Approve') toast.success('Claim Approved! ✅');
      else if (data.decision === 'Escalate') toast.warning('Claim Escalated for Review ⚠️');
      else toast.error('Claim Rejected ❌');
    } catch {
      clearInterval(interval);
      toast.error('Failed to connect to the verification server.');
    } finally {
      setIsSubmitting(false);
      setProcessingStage('');
    }
  };

  // ─── Decision Styling ───
  const getDecisionConfig = (d: string) => {
    if (d === 'Approve') return {
      bg: 'from-emerald-500 to-green-600',
      glow: 'shadow-emerald-500/25',
      border: 'border-emerald-400/50',
      badge: 'bg-emerald-100 text-emerald-800',
      icon: <CheckCircle2 className="h-8 w-8 text-white" />,
      label: 'APPROVED',
    };
    if (d === 'Escalate') return {
      bg: 'from-amber-500 to-orange-500',
      glow: 'shadow-amber-500/25',
      border: 'border-amber-400/50',
      badge: 'bg-amber-100 text-amber-800',
      icon: <AlertTriangle className="h-8 w-8 text-white" />,
      label: 'ESCALATED',
    };
    return {
      bg: 'from-red-500 to-rose-600',
      glow: 'shadow-red-500/25',
      border: 'border-red-400/50',
      badge: 'bg-red-100 text-red-800',
      icon: <XCircle className="h-8 w-8 text-white" />,
      label: 'REJECTED',
    };
  };

  // ─── Verification Check Items ───
  const getVerificationChecks = (r: ClaimResult) => [
    {
      label: 'Identity Verification',
      detail: r.name_verified
        ? `Name matches policy holder`
        : `"${r.customer_name}" does not match "${r.policy_holder_name}"`,
      status: r.name_verified ? 'pass' : (r.name_match_score >= 0.4 ? 'warn' : 'fail'),
      icon: <User className="h-4 w-4" />,
    },
    {
      label: 'Plate Verification',
      detail: r.plate_verified
        ? `Plate confirmed: ${r.detected_plate_text || 'N/A'}`
        : r.detected_plate_text
          ? `Detected "${r.detected_plate_text}" does not match "${r.vehicle_registration_no}"`
          : 'No plate detected in image',
      status: r.plate_verified ? 'pass' : (r.detected_plate_text ? 'fail' : 'warn'),
      icon: <ScanLine className="h-4 w-4" />,
    },
    {
      label: 'Damage Description Match',
      detail: r.cross_match_score >= 0.40
        ? `Photo matches description`
        : `Photo inconsistent with description`,
      status: r.cross_match_score >= 0.40 ? 'pass' : (r.cross_match_score >= 0.30 ? 'warn' : 'fail'),
      icon: <Eye className="h-4 w-4" />,
    },
    {
      label: 'Estimate Validation',
      detail: r.estimate_inflated
        ? `Inflated — Fair range: ${r.estimate_fair_range}`
        : r.estimate_fair_range
          ? `Within range: ${r.estimate_fair_range}`
          : 'N/A',
      status: r.estimate_inflated ? 'warn' : 'pass',
      icon: <FileWarning className="h-4 w-4" />,
    },
  ];

  const statusStyles = {
    pass: { dot: 'bg-emerald-500', bg: 'bg-emerald-50 border-emerald-200', text: 'text-emerald-700', label: 'PASS' },
    warn: { dot: 'bg-amber-500', bg: 'bg-amber-50 border-amber-200', text: 'text-amber-700', label: 'WARNING' },
    fail: { dot: 'bg-red-500', bg: 'bg-red-50 border-red-200', text: 'text-red-700', label: 'FAIL' },
  };

  // ─── Parse LLM response into sections ───
  const parseFinalResponse = (text: string) => {
    if (!text) return [];
    // Split on numbered headings like "1. Verified Information:" or "DECISION: ..."
    const lines = text.split('\n');
    const sections: { heading: string; content: string }[] = [];
    let currentHeading = '';
    let currentContent: string[] = [];

    for (const line of lines) {
      const headingMatch = line.match(/^\d+\.\s+(.+?)[:.]?\s*$/);
      const decisionMatch = line.match(/^DECISION:\s*(.+)$/i);

      if (decisionMatch) {
        // Skip the DECISION line — it's shown in the hero banner
        continue;
      } else if (headingMatch) {
        if (currentHeading || currentContent.length > 0) {
          sections.push({ heading: currentHeading, content: currentContent.join('\n').trim() });
        }
        currentHeading = headingMatch[1].replace(/:$/, '');
        currentContent = [];
      } else {
        currentContent.push(line);
      }
    }
    if (currentHeading || currentContent.length > 0) {
      sections.push({ heading: currentHeading, content: currentContent.join('\n').trim() });
    }
    return sections.filter(s => s.content.length > 0);
  };

  // ─── BERT Score Color ───
  const getBertColor = (score: number) => {
    if (score >= 0.40) return { bar: 'bg-emerald-500', text: 'text-emerald-600' };
    if (score >= 0.30) return { bar: 'bg-amber-500', text: 'text-amber-600' };
    return { bar: 'bg-red-500', text: 'text-red-600' };
  };

  return (
    <div className="space-y-6">
      <Card className="border-0 shadow-lg">
        <CardHeader className="border-b bg-gray-50/50 pb-6">
          <CardTitle className="text-2xl font-bold text-gray-800">Submit Damage Claim</CardTitle>
          <CardDescription className="text-gray-500 text-base mt-2">
            Provide details about the damage and upload photos for automated AI verification
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-6">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label htmlFor="userName">Full Name *</Label>
                <Input id="userName" placeholder="e.g., Alice Smith" value={userName} onChange={(e) => setUserName(e.target.value)} required />
              </div>
              <div className="space-y-2">
                <Label htmlFor="registrationNo">Registration Number *</Label>
                <Input id="registrationNo" placeholder="e.g., KA01 AB 1234" value={registrationNo} onChange={(e) => setRegistrationNo(e.target.value)} required />
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label htmlFor="claimType">Claim Type *</Label>
                <select
                  id="claimType"
                  value={claimType}
                  onChange={(e) => setClaimType(e.target.value)}
                  className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                >
                  <option value="partial_damage">Partial Damage</option>
                  <option value="theft">Theft</option>
                  <option value="total_loss">Total Loss</option>
                </select>
              </div>
              <div className="space-y-2">
                <Label htmlFor="repairEstimate">Garage Repair Estimate (₹)</Label>
                <Input id="repairEstimate" type="number" placeholder="e.g., 45000" value={repairEstimate} onChange={(e) => setRepairEstimate(e.target.value)} />
              </div>
            </div>

            <div className="space-y-2">
              <Label htmlFor="description">Damage Description *</Label>
              <Textarea id="description" placeholder="Describe the damage in detail..." value={description} onChange={(e) => setDescription(e.target.value)} rows={3} required />
            </div>

            <div className="space-y-2">
              <Label>Damage Photos * (Max 5)</Label>
              <div className="border-2 border-dashed rounded-lg p-6 text-center">
                <input type="file" accept="image/*" multiple onChange={handlePhotoUpload} className="hidden" id="photo-upload" disabled={photos.length >= 5} />
                <label htmlFor="photo-upload" className="cursor-pointer">
                  <Upload className="mx-auto h-12 w-12 text-gray-400" />
                  <p className="mt-2 text-sm text-gray-600">Click to upload damage photos</p>
                  <p className="text-xs text-gray-500 mt-1">PNG, JPG up to 10MB ({photos.length}/5)</p>
                </label>
              </div>
              {photoPreviews.length > 0 && (
                <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-5 gap-4 mt-4">
                  {photoPreviews.map((preview, index) => (
                    <div key={index} className="relative group">
                      <img src={preview} alt={`Photo ${index + 1}`} className="w-full h-32 object-cover rounded-lg" />
                      <button type="button" onClick={() => removePhoto(index)} className="absolute top-2 right-2 bg-red-500 text-white rounded-full p-1 opacity-0 group-hover:opacity-100 transition-opacity">
                        <X className="h-4 w-4" />
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <Button type="submit" size="lg" className="w-full bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-700 hover:to-indigo-700 text-white shadow-md transition-all duration-300 text-base" disabled={isSubmitting}>
              {isSubmitting ? processingStage || 'Processing...' : 'Run AI Verification Engine'}
            </Button>
          </form>
        </CardContent>
      </Card>

      {/* ═══════════════════ RESULTS PANEL ═══════════════════ */}
      {result && (() => {
        const config = getDecisionConfig(result.decision);
        const checks = getVerificationChecks(result);
        const bertColor = getBertColor(result.cross_match_score);
        const sections = parseFinalResponse(result.final_response);

        return (
          <div className="space-y-6 animate-in fade-in slide-in-from-bottom-4 duration-500">

            {/* ─── 1. Decision Hero Banner ─── */}
            <div className={`relative rounded-2xl overflow-hidden shadow-2xl ${config.glow}`}>
              <div className={`bg-gradient-to-r ${config.bg} p-6 md:p-8`}>
                <div className="flex items-center gap-4">
                  <div className="flex-shrink-0 bg-white/20 backdrop-blur-sm rounded-full p-3">
                    {config.icon}
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-3 mb-1">
                      <h2 className="text-2xl md:text-3xl font-extrabold text-white tracking-tight">
                        Decision: {config.label}
                      </h2>
                    </div>
                    <p className="text-white/85 text-sm md:text-base leading-relaxed line-clamp-2">
                      {result.reasoning.split(' | ')[0]}
                    </p>
                  </div>
                  {result.decision === 'Approve' && (
                    <div className="hidden md:flex flex-col items-end">
                      <span className="text-white/60 text-xs uppercase tracking-wider">Approved Amount</span>
                      <span className="text-3xl font-extrabold text-white">₹{result.idv_approved_amount?.toLocaleString('en-IN')}</span>
                    </div>
                  )}
                </div>
              </div>
              {/* Subtle shimmer effect */}
              <div className="absolute inset-0 bg-gradient-to-r from-transparent via-white/5 to-transparent -translate-x-full animate-[shimmer_3s_ease-in-out_infinite]" />
            </div>

            {/* ─── 2. Verification Checklist ─── */}
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
              {checks.map((check, i) => {
                const style = statusStyles[check.status as keyof typeof statusStyles];
                return (
                  <div
                    key={i}
                    className={`rounded-xl border p-4 transition-all duration-200 hover:shadow-md ${style.bg}`}
                  >
                    <div className="flex items-center justify-between mb-2">
                      <div className={`flex items-center gap-2 ${style.text}`}>
                        {check.icon}
                        <span className="text-xs font-bold uppercase tracking-wider">{check.label}</span>
                      </div>
                      <span className={`inline-flex items-center gap-1.5 text-[10px] font-bold uppercase tracking-wider px-2 py-0.5 rounded-full ${style.text} bg-white/60`}>
                        <span className={`h-1.5 w-1.5 rounded-full ${style.dot}`} />
                        {style.label}
                      </span>
                    </div>
                    <p className={`text-xs ${style.text} opacity-80 leading-relaxed`}>{check.detail}</p>
                  </div>
                );
              })}
            </div>

            {/* ─── 3. Key Metrics Cards ─── */}
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3">

              {/* Policy Type */}
              <div className="bg-white rounded-xl p-4 shadow-sm border border-gray-100 hover:shadow-md transition-shadow">
                <div className="flex items-center gap-2 mb-3">
                  <div className="p-1.5 bg-green-50 rounded-lg">
                    <ShieldCheck className="h-4 w-4 text-green-600" />
                  </div>
                  <span className="text-xs font-semibold text-gray-500 uppercase tracking-wider">Policy</span>
                </div>
                <p className={`text-sm font-bold ${result.policy_valid ? 'text-green-600' : 'text-red-600'}`}>
                  {result.policy_valid ? result.insurance_type : 'Invalid'}
                </p>
                <p className="text-[10px] text-gray-400 mt-1">
                  {result.policy_valid ? '✓ Verified' : '✗ Not Found'}
                </p>
              </div>

              {/* IDV */}
              <div className="bg-white rounded-xl p-4 shadow-sm border border-gray-100 hover:shadow-md transition-shadow">
                <div className="flex items-center gap-2 mb-3">
                  <div className="p-1.5 bg-amber-50 rounded-lg">
                    <IndianRupee className="h-4 w-4 text-amber-600" />
                  </div>
                  <span className="text-xs font-semibold text-gray-500 uppercase tracking-wider">IDV</span>
                </div>
                <p className="text-lg font-extrabold text-gray-900">₹{result.idv?.toLocaleString('en-IN')}</p>
              </div>

              {/* Depreciation */}
              <div className="bg-white rounded-xl p-4 shadow-sm border border-gray-100 hover:shadow-md transition-shadow">
                <div className="flex items-center gap-2 mb-3">
                  <div className="p-1.5 bg-red-50 rounded-lg">
                    <Percent className="h-4 w-4 text-red-500" />
                  </div>
                  <span className="text-xs font-semibold text-gray-500 uppercase tracking-wider">Depreciation</span>
                </div>
                <p className="text-lg font-extrabold text-gray-900">
                  {result.depreciation_applied}%
                </p>
                {result.zero_dep_addon && (
                  <span className="inline-block mt-1 text-[10px] font-bold bg-emerald-100 text-emerald-700 px-2 py-0.5 rounded-full">ZERO DEP</span>
                )}
              </div>

              {/* Approved Amount */}
              <div className="bg-white rounded-xl p-4 shadow-sm border border-gray-100 hover:shadow-md transition-shadow">
                <div className="flex items-center gap-2 mb-3">
                  <div className="p-1.5 bg-emerald-50 rounded-lg">
                    <IndianRupee className="h-4 w-4 text-emerald-600" />
                  </div>
                  <span className="text-xs font-semibold text-gray-500 uppercase tracking-wider">Net Amount</span>
                </div>
                <p className="text-lg font-extrabold text-emerald-700">₹{result.idv_approved_amount?.toLocaleString('en-IN')}</p>
              </div>
            </div>

            {/* ─── 4. IDV Assessment ─── */}
            <div className="grid grid-cols-1 gap-3">
              {result.idv_assessment && (
                <div className="bg-blue-50 rounded-xl p-4 border border-blue-100">
                  <div className="flex items-center gap-2 mb-2">
                    <CreditCard className="h-4 w-4 text-blue-600" />
                    <span className="text-xs font-semibold text-blue-600 uppercase tracking-wider">IDV Assessment</span>
                  </div>
                  <p className="text-xs text-blue-800 leading-relaxed">{result.idv_assessment}</p>
                </div>
              )}
            </div>

            {/* ─── 5. AI Verdict Engine ─── */}
            {result.final_response && (
              <div className="rounded-2xl overflow-hidden shadow-xl border border-slate-700/50">
                <div className="bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900 p-6">
                  {/* Header */}
                  <div className="flex items-center gap-2 mb-5 pb-3 border-b border-slate-700/50">
                    <div className="p-1.5 bg-blue-500/20 rounded-lg">
                      <Brain className="h-4 w-4 text-blue-400" />
                    </div>
                    <h3 className="text-sm font-bold text-blue-400 uppercase tracking-[0.2em]">
                      ClaimGuard AI Verdict Engine
                    </h3>
                  </div>

                  {/* Parsed Sections */}
                  {sections.length > 0 ? (
                    <div className="space-y-4">
                      {sections.map((section, i) => (
                        <div key={i} className="group">
                          {section.heading && (
                            <h4 className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-2 flex items-center gap-2">
                              <span className="h-px flex-1 bg-slate-700/50 max-w-[20px]" />
                              {section.heading}
                            </h4>
                          )}
                          <p className="text-sm leading-relaxed text-slate-300 pl-0.5">
                            {section.content}
                          </p>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div className="text-sm leading-relaxed whitespace-pre-wrap text-slate-300">
                      {result.final_response}
                    </div>
                  )}
                </div>
              </div>
            )}

          </div>
        );
      })()}
    </div>
  );
}
