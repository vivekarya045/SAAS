// Check if risk analysis data exists for scan
print('=== RISK ANALYSIS CHECK ===\n');

var scanId = '36654018-1f0d-47d4-8701-40e26e601a85';

// Check scan metadata
var scan = db.scans.findOne({_id: scanId});
if (scan) {
    print(`✓ Scan found: ${scan.domain}`);
    print(`  Status: ${scan.status}`);
    print(`  Risk Analysis Completed: ${!!scan.risk_analysis_completed}`);
    if (scan.risk_analysis_completed) {
        print(`  Completed at: ${scan.risk_analysis_completed_at}`);
    }
} else {
    print('✗ Scan not found');
}

print('\n=== SUBDOMAIN RISK DATA ===\n');

// Check subdomain results
var subdomains = db.subdomain_results.find({scan_id: scanId}).toArray();
print(`Total subdomains: ${subdomains.length}\n`);

subdomains.forEach(function(sub) {
    print(`Subdomain: ${sub.subdomain}`);
    print(`  Has risk_score: ${!!sub.risk_score}`);
    if (sub.risk_score !== undefined) {
        print(`  Risk Score: ${sub.risk_score}/100`);
    }
    print(`  Has risk_summary: ${!!sub.risk_summary}`);
    if (sub.risk_summary) {
        print(`  Summary: ${sub.risk_summary.substring(0, 100)}...`);
    }
    print(`  Has identified_risks: ${!!(sub.identified_risks && sub.identified_risks.length > 0)}`);
    if (sub.identified_risks) {
        print(`  Risks count: ${sub.identified_risks.length}`);
        sub.identified_risks.slice(0, 2).forEach(function(risk) {
            print(`    - ${risk}`);
        });
    }
    print(`  Has recommended_fixes: ${!!(sub.recommended_fixes && sub.recommended_fixes.length > 0)}`);
    if (sub.recommended_fixes) {
        print(`  Fixes count: ${sub.recommended_fixes.length}`);
    }
    print(`  Analyzed at: ${sub.risk_analyzed_at || 'N/A'}`);
    print('');
});
