// @ts-check

/* eslint-disable max-statements */

import assert from "node:assert";
import test from "node:test";
import { readFile, writeFile, copyFile, unlink, mkdtemp, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import numberedHeadingsUnique from "../index.cjs";
import { main as cli2 } from "markdownlint-cli2";

const numberedViolations = [
  'numbered-headings-unique-violations.md:5 error numbered-headings-unique Headings ending in a number must be unique in the document [Heading number "001" is not unique in the document.]',
  'numbered-headings-unique-violations.md:11 error numbered-headings-unique Headings ending in a number must be unique in the document [Heading number "Test 999" is not unique in the document.]',
  'numbered-headings-unique-violations.md:31 error numbered-headings-unique Headings ending in a number must be unique in the document [Heading number "Test 42" is not unique in the document.]',
  'numbered-headings-unique-violations.md:37 error numbered-headings-unique Headings ending in a number must be unique in the document [Heading number "t7" is not unique in the document.]',
  'numbered-headings-unique-violations.md:43 error numbered-headings-unique Headings ending in a number must be unique in the document [Heading number "t9" is not unique in the document.]',
  'numbered-headings-unique-violations.md:55 error numbered-headings-unique Headings ending in a number must be unique in the document [Heading number "test-13" is not unique in the document.]',
];
const customRules = numberedHeadingsUnique;
const sharedCases = JSON.parse(await readFile("test/shared-cases.json", "utf8"));
const paramsBase = {
  "argv": [ "numbered-headings-unique-violations.md" ],
  "directory": "test",
  "optionsOverride": {
    customRules,
    config: { "MD024": false }
  }
};

test("numbered headings unique violations", async () => {
  const messages = [];
  const params = {
    ...paramsBase,
    "logError": (message) => messages.push(message)
  };
  const result = await cli2(params);
  assert.equal(result, 1);
  assert.deepEqual(messages, numberedViolations);
});

test("fix replaces duplicate numbers with incremented values", async () => {
  const testFile = "test/numbered-headings-unique-violations-temp.md";
  
  // Create a temporary test file
  await copyFile("test/numbered-headings-unique-violations.md", testFile);
  
  try {
    // Apply fixes
    const params = {
      ...paramsBase,
      "argv": ["numbered-headings-unique-violations-temp.md"],
      "optionsOverride": {
        ...paramsBase.optionsOverride,
        "fix": true
      }
    };
    await cli2(params);
    
    // Read the fixed content
    const fixed = await readFile(testFile, "utf8");
    const lines = fixed.split(/\r?\n/u);
    
    // Verify the fixes
    assert.equal(lines[4], "## 002", "First duplicate '001' should become '002'");
    assert.equal(lines[10], "## Test 1000", "First duplicate 'Test 999' should become 'Test 1000'");
    assert.equal(lines[30], "### Test 1001", "First duplicate 'Test 42' should become 'Test 1001' (global max for 'Test ' prefix)");
    assert.equal(lines[36], "## Test 8 {#t13}", "Duplicate ID 't7' should become 't13' (global max for 't' prefix is 't12')");
    assert.equal(lines[42], "## Test 10 {#t14}", "ID 't9' clashing with plain heading 't9' should become 't14'");
    assert.equal(lines[54], "## Whatever {#test-1002}", "ID 'test-13' clashing with generated ID of 'Test 13' should become 'test-1002' (shared 'test-' series)");
    
    // Verify non-duplicates are unchanged
    assert.equal(lines[2], "## 001", "First occurrence of '001' should remain unchanged");
    assert.equal(lines[8], "## Test 999", "First occurrence of 'Test 999' should remain unchanged");
    assert.equal(lines[22], "### Test 42", "First occurrence of 'Test 42' should remain unchanged");
    assert.equal(lines[34], "## Test 7 {#t7}", "First occurrence of 't7' should remain unchanged");
    assert.equal(lines[40], "## t9", "First occurrence of 't9' should remain unchanged");
    assert.equal(lines[48], "## Test 11 {#t12}", "Same text with different IDs should remain unchanged");
  } finally {
    // Cleanup
    await unlink(testFile);
  }
});

test("fix handles multiple duplicates by incrementing sequentially", async () => {
  const testFile = "test/multiple-duplicates-temp.md";
  const content = `# Test

## Item 5

## Item 5

## Item 5

## Item 5
`;
  
  try {
    // Create test file
    await writeFile(testFile, content, "utf8");
    
    // Apply fixes
    const params = {
      "argv": [testFile],
      "directory": ".",
      "optionsOverride": {
        customRules,
        "fix": true
      }
    };
    await cli2(params);
    
    // Read the fixed content
    const fixed = await readFile(testFile, "utf8");
    const lines = fixed.split(/\r?\n/u);
    
    // First occurrence unchanged, rest incremented
    assert.equal(lines[2], "## Item 5");
    assert.equal(lines[4], "## Item 6");
    assert.equal(lines[6], "## Item 7");
    assert.equal(lines[8], "## Item 8");
  } finally {
    // Cleanup
    await unlink(testFile);
  }
});

// No config or fix tests for this rule (not applicable)

test("no issues in project files", async () => {
  const params = {
    "argv": [ "*.md" ],
  };
  const result = await cli2(params);
  assert.equal(result, 0);
});

test("shared scan and fix cases", async () => {
  const directory = await mkdtemp(join(tmpdir(), "numbered-headings-"));
  try {
    /* eslint-disable no-await-in-loop */
    for (const scenario of sharedCases) {
      const file = join(directory, "document.md");
      await writeFile(file, scenario.input);
      const messages = [];
      const params = {
        argv: ["document.md"],
        directory,
        optionsOverride: {
          customRules,
          config: { default: false, "numbered-headings-unique": true }
        },
        logError: (message) => messages.push(message)
      };
      await cli2(params);
      const lines = messages.map((message) => Number(/:(?<line>\d+) error/u.exec(message).groups.line));
      assert.deepEqual(lines.sort((left, right) => left - right), scenario.violations, scenario.name);
      await cli2({ ...params, optionsOverride: { ...params.optionsOverride, fix: true } });
      assert.equal(await readFile(file, "utf8"), scenario.fixed, scenario.name);
    }
    /* eslint-enable no-await-in-loop */
  } finally {
    await rm(directory, { recursive: true, force: true });
  }
});
