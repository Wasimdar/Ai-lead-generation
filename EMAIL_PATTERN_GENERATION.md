# Email Pattern Generation Feature

## Overview
This feature generates email patterns for lead contacts that don't have verified emails or LinkedIn profiles. It ensures no contact is without an email or LinkedIn, while clearly indicating whether the email is **Original (O)** or **Pattern-Generated (P)**.

## Key Features

### 1. **Email Pattern Generation**
- Automatically generates emails for contacts without verified email addresses
- Uses multiple email patterns in order of likelihood:
  - `first.last@company-domain` (primary)
  - `firstlast@company-domain`
  - `f.last@company-domain`
  - `first@company-domain`

### 2. **Original vs Pattern-Generated Indicators**
- **O (Original)**: Contact has an original/verified email or LinkedIn profile
- **P (Pattern)**: Contact's email was generated using the pattern inference system

### 3. **Visual Badges in UI**
- **P Badge** (Cyan): Shows pattern-generated emails with a lightning bolt icon
  - Displays the pattern used (e.g., "first.last@company-domain")
- **O Badge** (Emerald): Shows original/verified contacts
- Original confidence badge still shown for `verified` and `inferred` emails

## Database Changes

### Backend Models (`backend/app/models/leads.py`)
Added two new fields to the `Lead` model:
```python
email_pattern = Column(String)  # Pattern used to generate email
is_email_original = Column(String, default="true")  # "true" or "false"
```

### Backend Schemas (`backend/app/schemas/leads.py`)
Updated `LeadBase` and `LeadDecisionMaker` schemas with:
```python
email_pattern: Optional[str] = None
is_email_original: Optional[str] = "true"
```

## Backend Implementation

### AI Agents Service (`backend/app/services/ai_agents.py`)

#### New Method: `_generate_alternative_email_patterns()`
Generates multiple email pattern variations for a contact:
```python
def _generate_alternative_email_patterns(self, name: str, domain: str) -> List[tuple[str, str]]:
    """Generate alternative email patterns for a contact"""
    # Returns list of (email, pattern_description) tuples
```

#### Enhanced Method: `_infer_email()`
Now supports multiple pattern variations while returning the primary pattern.

#### Updated: `_extract_decision_makers_from_web()`
Now tracks pattern information:
```python
"email_pattern": pattern_desc if email else "",
"is_email_original": "false" if email else "true",
```

#### Updated: `contact_identification_agent()`
Enhanced to:
1. Generate email patterns for LinkedIn profiles without emails
2. Include domain extraction and pattern generation
3. Set `is_email_original="false"` for pattern-generated emails
4. Track the pattern used for transparency

```python
# For LinkedIn profiles without emails
if profile_name and domain:
    profile_email, profile_pattern = self._infer_email(profile_name, domain)
    profile_is_original = "false"
```

## Frontend Implementation

### Type Updates (`src/types/leads.ts`)
Added to `DecisionMaker` interface:
```typescript
emailPattern?: string;  // Pattern used to generate email
isEmailOriginal?: string;  // "true" for original, "false" for pattern-generated
```

### API Types (`src/api/leads.ts`)
Updated `decision_makers` array to include:
```typescript
email_pattern?: string;
is_email_original?: string;
```

### ContactCard Component (`src/components/leads/ContactCard.tsx`)
Enhanced to display:

1. **P Badge (Pattern-Generated)**
   - Cyan badge with lightning bolt icon
   - Shows when `isEmailOriginal === 'false'`
   - Displays the pattern used (e.g., "Pattern: first.last@company-domain")

2. **O Badge (Original)**
   - Emerald badge with shield icon
   - Shows when `isEmailOriginal !== 'false'` and email exists

3. **Conditional Rendering**
   - Only shows one badge at a time (P takes precedence)
   - Falls back to emailConfidence badge for other cases
   - Pattern description shown as subtle text below relevance reason

### Mock Data (`src/data/mockData.ts`)
Updated examples:
```typescript
// Pattern-generated email
{ 
  id: 'd3', 
  name: 'Michelle Park', 
  email: 'mpark@meridianfg.com', 
  emailConfidence: 'pattern-based',
  emailPattern: 'first.last@company-domain',
  isEmailOriginal: 'false'
},

// Original email
{ 
  id: 'd1', 
  name: 'Sarah Chen', 
  email: 'schen@meridianfg.com', 
  emailConfidence: 'verified',
  isEmailOriginal: 'true'
},
```

## Flow

1. **Lead Discovery** → AI agents identify contacts
2. **LinkedIn Enrichment** → Extract LinkedIn profiles
3. **Pattern Generation** → For contacts without emails:
   - Extract company domain
   - Generate email using contact name + domain
   - Mark as `is_email_original="false"`
   - Store the pattern used
4. **Display** → UI shows P or O badge based on `is_email_original` value

## Usage Examples

### Before (No Pattern Generation)
- LinkedIn profile found but no email ❌
- No way to reach contact ❌

### After (With Pattern Generation)
- LinkedIn profile found → Generate email `firstname.lastname@company.com`
- Display as **P** badge indicating pattern-generated
- User can see the pattern used
- Still has LinkedIn URL as fallback ✅

## Benefits

✅ **No Contacts Left Behind**: Every contact has at least one contact method  
✅ **Transparency**: Users know which emails are generated vs original  
✅ **Pattern Visibility**: Shows which pattern was used for generation  
✅ **Fallback Options**: LinkedIn URL still available for verified contacts  
✅ **Quick Identification**: P and O badges make it instantly clear at a glance  
✅ **Data Quality**: Clear distinction helps teams manage outreach strategy  

## Implementation Checklist

- [x] Add database fields to Lead model
- [x] Update backend schemas
- [x] Enhance email pattern generation logic
- [x] Update contact identification agent
- [x] Add pattern generation for LinkedIn profiles
- [x] Update frontend types and interfaces
- [x] Create P/O badge indicators in ContactCard
- [x] Display pattern information in UI
- [x] Update mock data with examples
- [x] Maintain backward compatibility

## Testing Recommendations

1. Test email pattern generation for various name formats
2. Verify P and O badges display correctly
3. Check pattern information is visible in UI
4. Ensure LinkedIn URLs still work as fallback
5. Test with contacts missing both email and LinkedIn
6. Verify database migration handles new fields

## Future Enhancements

- [ ] Support more email pattern variations (company-specific)
- [ ] ML-based pattern selection based on company domain analysis
- [ ] Email validation API integration
- [ ] Pattern confidence scoring
- [ ] Batch pattern generation for existing contacts
- [ ] Export includes P/O indicator
