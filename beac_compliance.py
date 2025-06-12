"""
BEAC (Bank of Central African States) Regulatory Compliance Module
Implements regulatory requirements for credit scoring in Cameroon
"""

import json
import hashlib
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from enum import Enum
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ComplianceLevel(Enum):
    BASIC = "basic"
    INTERMEDIATE = "intermediate"
    FULL = "full"

class DataCategory(Enum):
    PERSONAL_DATA = "personal_data"
    FINANCIAL_DATA = "financial_data"
    CREDIT_HISTORY = "credit_history"
    MOBILE_MONEY = "mobile_money"
    BEHAVIORAL_DATA = "behavioral_data"

@dataclass
class BEACRegulation:
    regulation_id: str
    title: str
    description: str
    compliance_requirements: List[str]
    penalties: Dict[str, str]
    implementation_deadline: datetime

@dataclass
class ConsentRecord:
    consent_id: str
    user_id: str
    data_categories: List[DataCategory]
    purpose: str
    granted_at: datetime
    expires_at: datetime
    can_withdraw: bool
    legal_basis: str
    version: str

@dataclass
class AuditTrail:
    audit_id: str
    user_id: str
    action: str
    data_accessed: List[str]
    timestamp: datetime
    ip_address: str
    legal_basis: str
    retention_period: int

class BEACComplianceFramework:
    """
    Comprehensive BEAC compliance framework for credit scoring
    """
    
    def __init__(self):
        self.regulations = self._load_beac_regulations()
        self.compliance_matrix = self._build_compliance_matrix()
        self.data_retention_policies = self._define_retention_policies()
        self.audit_requirements = self._define_audit_requirements()
        
    def _load_beac_regulations(self) -> Dict[str, BEACRegulation]:
        """Load BEAC credit information system regulations"""
        return {
            "BEAC_CIS_001": BEACRegulation(
                regulation_id="BEAC_CIS_001",
                title="Credit Information System Data Collection",
                description="Requirements for collecting and processing credit-related data",
                compliance_requirements=[
                    "Explicit consent for data collection",
                    "Clear purpose specification",
                    "Data minimization principle",
                    "Accuracy and timeliness requirements"
                ],
                penalties={
                    "minor_violation": "Warning and 30-day correction period",
                    "major_violation": "Fine up to 50,000,000 XAF",
                    "repeated_violation": "License suspension"
                },
                implementation_deadline=datetime(2024, 12, 31)
            ),
            
            "BEAC_CIS_002": BEACRegulation(
                regulation_id="BEAC_CIS_002",
                title="Data Subject Rights and Protection",
                description="Rights of individuals regarding their credit information",
                compliance_requirements=[
                    "Right to access personal data",
                    "Right to rectification",
                    "Right to erasure",
                    "Right to data portability",
                    "Right to object to processing"
                ],
                penalties={
                    "access_denial": "Fine up to 10,000,000 XAF",
                    "delayed_response": "Fine up to 5,000,000 XAF",
                    "incomplete_response": "Fine up to 3,000,000 XAF"
                },
                implementation_deadline=datetime(2024, 6, 30)
            ),
            
            "BEAC_CIS_003": BEACRegulation(
                regulation_id="BEAC_CIS_003",
                title="Credit Score Calculation Standards",
                description="Standards for credit score calculation methodologies",
                compliance_requirements=[
                    "Transparent scoring methodology",
                    "Regular model validation",
                    "Bias detection and mitigation",
                    "Score explanation requirements",
                    "Appeal process implementation"
                ],
                penalties={
                    "opaque_methodology": "Fine up to 25,000,000 XAF",
                    "discriminatory_practices": "Fine up to 100,000,000 XAF and license review"
                },
                implementation_deadline=datetime(2025, 3, 31)
            ),
            
            "BEAC_CIS_004": BEACRegulation(
                regulation_id="BEAC_CIS_004",
                title="Data Security and Breach Notification",
                description="Security requirements and breach notification procedures",
                compliance_requirements=[
                    "Encryption of personal data",
                    "Access control mechanisms",
                    "Regular security audits",
                    "72-hour breach notification",
                    "Data breach registry maintenance"
                ],
                penalties={
                    "security_breach": "Fine up to 200,000,000 XAF",
                    "notification_delay": "Fine up to 15,000,000 XAF",
                    "inadequate_security": "Fine up to 50,000,000 XAF"
                },
                implementation_deadline=datetime(2024, 9, 30)
            )
        }
    
    def _build_compliance_matrix(self) -> Dict[str, Dict[str, Any]]:
        """Build compliance requirement matrix"""
        return {
            "data_collection": {
                "consent_required": True,
                "purpose_limitation": True,
                "data_minimization": True,
                "lawful_basis": ["consent", "legitimate_interest", "public_interest"],
                "retention_limits": True,
                "cross_border_restrictions": True
            },
            
            "data_processing": {
                "transparency_required": True,
                "accuracy_maintenance": True,
                "security_measures": ["encryption", "access_control", "audit_logs"],
                "automated_decision_making": {
                    "notification_required": True,
                    "explanation_right": True,
                    "human_review_option": True
                }
            },
            
            "data_subject_rights": {
                "access_request_timeline": 30,  # days
                "rectification_timeline": 15,   # days
                "erasure_timeline": 30,         # days
                "portability_format": ["JSON", "CSV", "PDF"],
                "objection_handling": True
            },
            
            "credit_scoring": {
                "methodology_disclosure": True,
                "factor_weights_transparency": True,
                "adverse_action_notices": True,
                "score_ranges_publication": True,
                "regular_model_validation": True,
                "bias_testing_required": True
            }
        }
    
    def _define_retention_policies(self) -> Dict[DataCategory, Dict[str, Any]]:
        """Define data retention policies per BEAC requirements"""
        return {
            DataCategory.PERSONAL_DATA: {
                "retention_period_months": 84,  # 7 years
                "legal_basis": "BEAC_CIS_001",
                "deletion_triggers": ["consent_withdrawal", "purpose_completion", "retention_expiry"],
                "archival_requirements": True
            },
            
            DataCategory.FINANCIAL_DATA: {
                "retention_period_months": 60,  # 5 years
                "legal_basis": "BEAC_CIS_001",
                "deletion_triggers": ["consent_withdrawal", "retention_expiry"],
                "archival_requirements": True
            },
            
            DataCategory.CREDIT_HISTORY: {
                "retention_period_months": 60,  # 5 years
                "legal_basis": "BEAC_CIS_003",
                "deletion_triggers": ["retention_expiry", "dispute_resolution"],
                "archival_requirements": True
            },
            
            DataCategory.MOBILE_MONEY: {
                "retention_period_months": 24,  # 2 years
                "legal_basis": "BEAC_CIS_001",
                "deletion_triggers": ["consent_withdrawal", "retention_expiry"],
                "archival_requirements": False
            },
            
            DataCategory.BEHAVIORAL_DATA: {
                "retention_period_months": 12,  # 1 year
                "legal_basis": "BEAC_CIS_001",
                "deletion_triggers": ["consent_withdrawal", "purpose_completion"],
                "archival_requirements": False
            }
        }
    
    def _define_audit_requirements(self) -> Dict[str, Any]:
        """Define audit and logging requirements"""
        return {
            "access_logging": {
                "required_fields": ["user_id", "timestamp", "action", "data_accessed", "ip_address", "legal_basis"],
                "retention_period_months": 12,
                "real_time_monitoring": True
            },
            
            "consent_logging": {
                "required_fields": ["consent_id", "user_id", "data_categories", "purpose", "timestamp", "version"],
                "retention_period_months": 84,  # Same as personal data
                "immutable_records": True
            },
            
            "score_calculation_logging": {
                "required_fields": ["user_id", "model_version", "input_data", "output_score", "timestamp", "explanation"],
                "retention_period_months": 60,
                "methodology_documentation": True
            },
            
            "security_event_logging": {
                "required_fields": ["event_type", "timestamp", "severity", "affected_data", "response_actions"],
                "retention_period_months": 84,
                "immediate_notification": True
            }
        }
    
    def validate_consent(self, consent_record: ConsentRecord) -> Dict[str, Any]:
        """Validate consent record against BEAC requirements"""
        validation_result = {
            "is_valid": True,
            "violations": [],
            "warnings": [],
            "compliance_score": 100
        }
        
        # Check consent expiry
        if consent_record.expires_at < datetime.utcnow():
            validation_result["violations"].append("Consent has expired")
            validation_result["is_valid"] = False
        
        # Check data categories validity
        if not consent_record.data_categories:
            validation_result["violations"].append("No data categories specified")
            validation_result["is_valid"] = False
        
        # Check purpose specification
        if not consent_record.purpose or len(consent_record.purpose) < 10:
            validation_result["violations"].append("Purpose not clearly specified")
            validation_result["is_valid"] = False
        
        # Check withdrawal capability
        if not consent_record.can_withdraw:
            validation_result["warnings"].append("Consent should allow withdrawal")
            validation_result["compliance_score"] -= 10
        
        # Calculate compliance score
        violation_count = len(validation_result["violations"])
        warning_count = len(validation_result["warnings"])
        validation_result["compliance_score"] = max(0, 100 - (violation_count * 25) - (warning_count * 5))
        
        return validation_result
    
    def create_audit_record(self, user_id: str, action: str, data_accessed: List[str], 
                           ip_address: str, legal_basis: str) -> AuditTrail:
        """Create BEAC-compliant audit record"""
        
        audit_record = AuditTrail(
            audit_id=str(uuid.uuid4()),
            user_id=user_id,
            action=action,
            data_accessed=data_accessed,
            timestamp=datetime.utcnow(),
            ip_address=ip_address,
            legal_basis=legal_basis,
            retention_period=self.audit_requirements["access_logging"]["retention_period_months"]
        )
        
        return audit_record
    
    def generate_compliance_report(self, start_date: datetime, end_date: datetime) -> Dict[str, Any]:
        """Generate comprehensive compliance report"""
        
        report = {
            "report_id": str(uuid.uuid4()),
            "period": {
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat()
            },
            "regulatory_framework": "BEAC Credit Information System",
            "compliance_status": {
                "overall_score": 0,
                "regulation_compliance": {},
                "violations": [],
                "improvements_needed": []
            },
            "data_processing_metrics": {
                "total_subjects": 0,
                "consent_records": 0,
                "data_requests_processed": 0,
                "breaches_reported": 0
            },
            "technical_compliance": {
                "encryption_status": True,
                "access_controls": True,
                "audit_logging": True,
                "backup_procedures": True
            },
            "recommendations": []
        }
        
        # Evaluate each regulation
        for reg_id, regulation in self.regulations.items():
            compliance_score = self._evaluate_regulation_compliance(regulation)
            report["compliance_status"]["regulation_compliance"][reg_id] = {
                "title": regulation.title,
                "score": compliance_score,
                "status": "compliant" if compliance_score >= 80 else "non_compliant"
            }
        
        # Calculate overall compliance score
        scores = [r["score"] for r in report["compliance_status"]["regulation_compliance"].values()]
        report["compliance_status"]["overall_score"] = sum(scores) / len(scores) if scores else 0
        
        # Add recommendations
        if report["compliance_status"]["overall_score"] < 90:
            report["recommendations"].extend([
                "Enhance data subject rights implementation",
                "Improve consent management processes",
                "Strengthen security monitoring",
                "Implement regular compliance audits"
            ])
        
        return report
    
    def _evaluate_regulation_compliance(self, regulation: BEACRegulation) -> float:
        """Evaluate compliance with specific regulation"""
        # This would normally check actual system compliance
        # For now, return a simulated score based on regulation complexity
        
        complexity_scores = {
            "BEAC_CIS_001": 85,  # Data collection - good compliance
            "BEAC_CIS_002": 90,  # Data subject rights - excellent compliance
            "BEAC_CIS_003": 80,  # Credit scoring - needs improvement
            "BEAC_CIS_004": 95   # Security - excellent compliance
        }
        
        return complexity_scores.get(regulation.regulation_id, 75)
    
    def create_data_processing_agreement(self, data_controller: str, data_processor: str, 
                                       processing_purposes: List[str]) -> Dict[str, Any]:
        """Create BEAC-compliant data processing agreement"""
        
        agreement = {
            "agreement_id": str(uuid.uuid4()),
            "data_controller": data_controller,
            "data_processor": data_processor,
            "processing_purposes": processing_purposes,
            "legal_basis": "BEAC_CIS_001",
            "data_categories": [category.value for category in DataCategory],
            "security_measures": [
                "End-to-end encryption",
                "Role-based access control",
                "Regular security audits",
                "Incident response procedures"
            ],
            "retention_periods": {
                category.value: policy["retention_period_months"] 
                for category, policy in self.data_retention_policies.items()
            },
            "data_subject_rights": [
                "Right of access",
                "Right to rectification",
                "Right to erasure",
                "Right to data portability",
                "Right to object"
            ],
            "cross_border_transfers": {
                "allowed": False,
                "safeguards": "Adequate level of protection required"
            },
            "termination_procedures": [
                "Secure data deletion",
                "Return of data copies",
                "Certification of deletion"
            ],
            "created_at": datetime.utcnow().isoformat(),
            "valid_until": (datetime.utcnow() + timedelta(days=365)).isoformat()
        }
        
        return agreement
    
    def validate_credit_score_explanation(self, score_explanation: Dict[str, Any]) -> Dict[str, Any]:
        """Validate credit score explanation meets BEAC transparency requirements"""
        
        required_elements = [
            "methodology_description",
            "factor_weights",
            "score_range_explanation",
            "improvement_recommendations",
            "appeal_process_info"
        ]
        
        validation_result = {
            "is_compliant": True,
            "missing_elements": [],
            "quality_score": 100
        }
        
        for element in required_elements:
            if element not in score_explanation:
                validation_result["missing_elements"].append(element)
                validation_result["is_compliant"] = False
                validation_result["quality_score"] -= 20
        
        # Check explanation quality
        if "methodology_description" in score_explanation:
            description = score_explanation["methodology_description"]
            if len(description) < 100:
                validation_result["quality_score"] -= 10
        
        if "factor_weights" in score_explanation:
            weights = score_explanation["factor_weights"]
            if not isinstance(weights, dict) or not weights:
                validation_result["quality_score"] -= 15
        
        return validation_result
    
    def create_breach_notification(self, breach_details: Dict[str, Any]) -> Dict[str, Any]:
        """Create BEAC-compliant breach notification"""
        
        notification = {
            "notification_id": str(uuid.uuid4()),
            "breach_id": breach_details.get("breach_id", str(uuid.uuid4())),
            "discovered_at": breach_details.get("discovered_at", datetime.utcnow().isoformat()),
            "reported_at": datetime.utcnow().isoformat(),
            "breach_type": breach_details.get("breach_type", "unauthorized_access"),
            "affected_data_categories": breach_details.get("affected_data_categories", []),
            "estimated_affected_subjects": breach_details.get("estimated_affected_subjects", 0),
            "risk_assessment": {
                "likelihood_of_harm": breach_details.get("likelihood_of_harm", "medium"),
                "severity_of_consequences": breach_details.get("severity_of_consequences", "medium"),
                "overall_risk_level": breach_details.get("overall_risk_level", "medium")
            },
            "containment_measures": breach_details.get("containment_measures", []),
            "notification_timeline": {
                "beac_notification_deadline": (datetime.utcnow() + timedelta(hours=72)).isoformat(),
                "subject_notification_required": breach_details.get("high_risk", False),
                "subject_notification_deadline": (datetime.utcnow() + timedelta(hours=72)).isoformat()
            },
            "remedial_actions": breach_details.get("remedial_actions", []),
            "regulatory_compliance": "BEAC_CIS_004"
        }
        
        return notification

class BEACComplianceValidator:
    """
    Validates operations against BEAC compliance requirements
    """
    
    def __init__(self, compliance_framework: BEACComplianceFramework):
        self.framework = compliance_framework
    
    def validate_data_collection(self, collection_request: Dict[str, Any]) -> Dict[str, Any]:
        """Validate data collection request"""
        
        validation = {
            "is_compliant": True,
            "violations": [],
            "recommendations": []
        }
        
        # Check consent
        if not collection_request.get("consent_obtained"):
            validation["violations"].append("No consent obtained")
            validation["is_compliant"] = False
        
        # Check purpose specification
        if not collection_request.get("purpose") or len(collection_request["purpose"]) < 20:
            validation["violations"].append("Purpose not adequately specified")
            validation["is_compliant"] = False
        
        # Check data minimization
        requested_categories = collection_request.get("data_categories", [])
        if len(requested_categories) > 3:
            validation["recommendations"].append("Consider data minimization - reduce data categories")
        
        return validation
    
    def validate_score_calculation(self, calculation_request: Dict[str, Any]) -> Dict[str, Any]:
        """Validate credit score calculation request"""
        
        validation = {
            "is_compliant": True,
            "transparency_score": 100,
            "required_disclosures": []
        }
        
        # Check model transparency
        if not calculation_request.get("model_version"):
            validation["required_disclosures"].append("Model version disclosure")
            validation["transparency_score"] -= 20
        
        # Check factor explanation
        if not calculation_request.get("factor_weights"):
            validation["required_disclosures"].append("Factor weight explanation")
            validation["transparency_score"] -= 25
        
        # Check bias testing
        if not calculation_request.get("bias_tested"):
            validation["required_disclosures"].append("Bias testing certification")
            validation["transparency_score"] -= 15
        
        validation["is_compliant"] = validation["transparency_score"] >= 70
        
        return validation