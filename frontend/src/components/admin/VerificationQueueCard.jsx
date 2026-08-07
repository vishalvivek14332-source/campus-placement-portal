import { useState } from "react";
import Card from "../ui/Card";
import Badge from "../ui/Badge";
import Button from "../ui/Button";
import Skeleton from "../ui/Skeleton";
import Alert from "../ui/Alert";
import EmptyState from "../ui/EmptyState";

/**
 * VerificationQueueCard — list of companies awaiting verification with quick actions.
 *
 * @param {{
 *   companies?: object[],
 *   isLoading?: boolean,
 *   error?: string|null,
 *   onVerify?: (companyId: number) => Promise<void>|void,
 * }} props
 */
export default function VerificationQueueCard({
  companies = [],
  isLoading = false,
  error = null,
  onVerify,
}) {
  const [processingId, setProcessingId] = useState(null);
  const [actionError, setActionError] = useState(null);

  const handleVerify = async (companyId) => {
    if (!onVerify) return;
    setProcessingId(companyId);
    setActionError(null);
    try {
      await onVerify(companyId);
    } catch (err) {
      setActionError(
        err?.response?.data?.message || err?.message || "Failed to verify company."
      );
    } finally {
      setProcessingId(null);
    }
  };

  return (
    <Card title="Verification Queue" subtitle="Companies waiting for administrative verification.">
      {isLoading && <Skeleton variant="text" lines={2} />}

      {!isLoading && (error || actionError) && (
        <Alert variant="error" className="mb-3">
          {actionError || error}
        </Alert>
      )}

      {!isLoading && companies.length === 0 && (
        <EmptyState title="No companies awaiting verification." />
      )}

      {!isLoading && companies.length > 0 && (
        <ul className="divide-y divide-gray-100">
          {companies.map((company) => {
            const isProcessing = processingId === company.id;
            return (
              <li key={company.id} className="flex flex-wrap items-center justify-between py-3 text-sm gap-2">
                <div>
                  <p className="font-medium text-gray-900">{company.name}</p>
                  <p className="text-xs text-gray-500">
                    {company.industry ?? "Industry not set"} • {company.email ?? company.hr_email ?? "No contact email"}
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <Badge variant="warning">Pending</Badge>
                  {onVerify && (
                    <Button
                      size="sm"
                      variant="primary"
                      isLoading={isProcessing}
                      onClick={() => handleVerify(company.id)}
                    >
                      Approve
                    </Button>
                  )}
                </div>
              </li>
            );
          })}
        </ul>
      )}
    </Card>
  );
}
